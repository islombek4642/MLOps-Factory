import { api, db, fetch } from 'sdk';
import { eq } from 'sdk/db';
import { botSettings } from '../schema.js';

const HELP_TEXT = [
  'MLOps Factory Serverless Bot buyruqlari:',
  '/start - Botni ishga tushirish',
  '/set_backend <url> - Backend (tunnel/server) manzilini sozlash',
  '/link <kod> - Web akkaunt bilan bog‘lash',
  '/datasets - Datasetlar ro‘yxati',
  '/run <dataset_id> [baseline|gbdt] - O‘qitishni boshlash',
  '/status <job_id> - Vazifa holati',
  '/alerts - Oxirgi ogohlantirishlar',
  '/history - Oxirgi vazifalar tarixi',
  '/report - Umumiy hisobot',
  '/help - Yordam',
].join('\n');

async function getBackendUrl() {
  const row = await db
    .select()
    .from(botSettings)
    .where(eq(botSettings.key, 'backend_url'))
    .get();
  return row ? row.value.replace(/\/+$/, '') : null;
}

async function callBackend(url, method = 'GET', body = null) {
  const opts = {
    method,
    headers: { 'Content-Type': 'application/json' },
  };
  if (body !== null) {
    opts.body = JSON.stringify(body);
  }
  const res = await fetch(url, opts);
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }
  if (!res.ok) {
    throw new Error(data?.detail || `HTTP ${res.status}`);
  }
  return data;
}

async function reply(chatId, text) {
  await api.sendMessage({ chat_id: chatId, text });
}

export default async function (message) {
  const chatId = message.chat.id;
  const rawText = (message.text ?? '').trim();
  if (!rawText) return;

  const parts = rawText.split(/\s+/);
  const cmd = parts[0].split('@')[0].toLowerCase();
  const args = parts.slice(1);

  if (cmd === '/start') {
    await reply(
      chatId,
      [
        'Assalomu alaykum! MLOps Factory Serverless botiga xush kelibsiz.',
        '1) Lokal kompyuteringizdagi backend tunnel manzilini kiriting: /set_backend https://...',
        '2) Web dashboarddan olgan kodni yuboring: /link <KOD>',
        '',
        'Buyruqlar ro‘yxati: /help',
      ].join('\n')
    );
    return;
  }

  if (cmd === '/help') {
    await reply(chatId, HELP_TEXT);
    return;
  }

  if (cmd === '/set_backend') {
    const url = (args[0] || '').trim().replace(/\/+$/, '');
    if (!url.startsWith('http://') && !url.startsWith('https://')) {
      await reply(chatId, 'Foydalanish: /set_backend https://sizning-tunnel-manzil.trycloudflare.com');
      return;
    }
    await db
      .insert(botSettings)
      .values({ key: 'backend_url', value: url })
      .onConflictDoUpdate({
        target: botSettings.key,
        set: { value: url },
      })
      .run();
    await reply(chatId, `Backend manzili saqlandi: ${url}`);
    return;
  }

  const backendUrl = await getBackendUrl();
  if (!backendUrl) {
    await reply(
      chatId,
      'Avval backend manzilini sozlang: /set_backend https://sizning-manzilingiz'
    );
    return;
  }

  try {
    if (cmd === '/link') {
      const code = (args[0] || '').trim();
      if (!code) {
        await reply(chatId, 'Foydalanish: /link <KOD>');
        return;
      }
      const res = await callBackend(`${backendUrl}/api/v1/bot/verify-link`, 'POST', {
        code,
        telegram_chat_id: String(chatId),
        telegram_username: message.from?.username ?? null,
      });
      await reply(chatId, `Akkaunt bog‘landi: ${res.username} (rol: ${res.role})`);
      return;
    }

    if (cmd === '/datasets') {
      const rows = await callBackend(`${backendUrl}/api/v1/bot/by-chat/${chatId}/datasets`);
      if (!rows.length) {
        await reply(chatId, 'Datasetlar topilmadi.');
        return;
      }
      const lines = ['Datasetlar:'];
      for (const d of rows) {
        lines.push(`- #${d.id} ${d.dataset_id} v${d.version} (${d.row_count} qator)`);
      }
      await reply(chatId, lines.join('\n'));
      return;
    }

    if (cmd === '/run') {
      const datasetId = Number(args[0]);
      if (!Number.isInteger(datasetId)) {
        await reply(chatId, 'Foydalanish: /run <dataset_id> [baseline|gbdt]');
        return;
      }
      const modelType = args[1] === 'baseline' ? 'baseline' : 'gbdt';
      const job = await callBackend(`${backendUrl}/api/v1/bot/by-chat/${chatId}/run`, 'POST', {
        dataset_record_id: datasetId,
        model_type: modelType,
      });
      await reply(
        chatId,
        `Vazifa #${job.id} yakunlandi: holat=${job.status}, gate=${job.passed_gate ? 'O‘tdi' : 'O‘tmadi'}`
      );
      return;
    }

    if (cmd === '/status') {
      const jobId = Number(args[0]);
      if (!Number.isInteger(jobId)) {
        await reply(chatId, 'Foydalanish: /status <job_id>');
        return;
      }
      const job = await callBackend(`${backendUrl}/api/v1/bot/by-chat/${chatId}/status/${jobId}`);
      await reply(
        chatId,
        `Vazifa #${job.id} (${job.model_type}): holat=${job.status}, gate=${job.passed_gate ? 'O‘tdi' : 'O‘tmadi'}`
      );
      return;
    }

    if (cmd === '/alerts') {
      const alerts = await callBackend(`${backendUrl}/api/v1/bot/by-chat/${chatId}/alerts`);
      if (!alerts.length) {
        await reply(chatId, 'Hozircha ogohlantirishlar yo‘q.');
        return;
      }
      await reply(chatId, alerts.map((a) => `[${a.severity.toUpperCase()}] ${a.message}`).join('\n'));
      return;
    }

    if (cmd === '/history') {
      const jobs = await callBackend(`${backendUrl}/api/v1/bot/by-chat/${chatId}/history`);
      if (!jobs.length) {
        await reply(chatId, 'O‘qitish tarixi bo‘sh.');
        return;
      }
      await reply(
        chatId,
        jobs
          .map((j) => `- Vazifa #${j.id} (${j.model_type}): ${j.status}, gate=${j.passed_gate ? 'O‘tdi' : 'O‘tmadi'}`)
          .join('\n')
      );
      return;
    }

    if (cmd === '/report') {
      const r = await callBackend(`${backendUrl}/api/v1/bot/by-chat/${chatId}/report`);
      const prod = r.production_version ? `v${r.production_version}` : 'yo‘q';
      await reply(
        chatId,
        [
          'MLOps Factory Hisoboti:',
          `- Datasetlar: ${r.datasets_count}`,
          `- O‘qitish vazifalari: ${r.jobs_count}`,
          `- Model versiyalari: ${r.models_count}`,
          `- Production model: ${prod}`,
        ].join('\n')
      );
      return;
    }

    await reply(chatId, 'Noma’lum buyruq. Yordam uchun /help yuboring.');
  } catch (err) {
    await reply(chatId, `Xatolik: ${err.message}`);
  }
}
