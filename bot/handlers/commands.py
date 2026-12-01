"""Aiogram 3 command handlers for MLOps Factory."""

from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from bot.client import BackendBotClient, BackendBotError

router = Router()


def build_help_text() -> str:
    """Return available Telegram bot commands."""
    return (
        "MLOps Factory Bot buyruqlari:\n"
        "/start - Botni ishga tushirish\n"
        "/link <kod> - Web akkaunt bilan bog'lash\n"
        "/help - Buyruqlar ro'yxati\n"
        "/datasets - Datasetlar ro'yxati\n"
        "/upload - CSV dataset yuborish yo'riqnomasi\n"
        "/run <dataset_id> [baseline|gbdt] - Training boshlash\n"
        "/status <job_id> - Vazifa holati\n"
        "/alerts - Oxirgi ogohlantirishlar\n"
        "/report - Umumiy hisobot\n"
        "/history - Oxirgi joblar tarixi"
    )


def format_datasets_text(datasets: list[dict]) -> str:
    """Format dataset list for Telegram."""
    if not datasets:
        return "Datasetlar topilmadi."
    lines = ["Datasetlar:"]
    for d in datasets:
        lines.append(
            f"- #{d['id']} {d['dataset_id']} v{d['version']} ({d['row_count']} qator)"
        )
    return "\n".join(lines)


def format_report_text(report: dict) -> str:
    """Format platform summary report for Telegram."""
    prod = f"v{report['production_version']}" if report.get("production_version") else "yo'q"
    return (
        "MLOps Factory Hisoboti:\n"
        f"- Datasetlar: {report['datasets_count']}\n"
        f"- Training joblar: {report['jobs_count']}\n"
        f"- Model versiyalari: {report['models_count']}\n"
        f"- Production model: {prod}"
    )


@router.message(Command("start"))
async def cmd_start(message: Message):
    await message.answer(
        "Assalomu alaykum! MLOps Factory botiga xush kelibsiz.\n"
        "Web dashboarddan olgan bir martalik kod bilan bog'lanish uchun:\n"
        "/link <KOD>\n\nYordam: /help"
    )


@router.message(Command("help"))
async def cmd_help(message: Message):
    await message.answer(build_help_text())


@router.message(Command("link"))
async def cmd_link(message: Message, command: CommandObject, api: BackendBotClient):
    code = (command.args or "").strip()
    if not code:
        await message.answer("Foydalanish: /link <KOD>")
        return
    try:
        res = await api.verify_link(
            code=code,
            chat_id=str(message.chat.id),
            username=message.from_user.username if message.from_user else None,
        )
        await message.answer(f"Akkaunt bog'landi: {res['username']} (rol: {res['role']})")
    except BackendBotError as exc:
        await message.answer(f"Xatolik: {exc.detail}")


@router.message(Command("datasets"))
async def cmd_datasets(message: Message, api: BackendBotClient):
    try:
        data = await api.list_datasets(str(message.chat.id))
        await message.answer(format_datasets_text(data))
    except BackendBotError as exc:
        await message.answer(f"Xatolik: {exc.detail}")


@router.message(Command("run"))
async def cmd_run(message: Message, command: CommandObject, api: BackendBotClient):
    parts = (command.args or "").split()
    if not parts or not parts[0].isdigit():
        await message.answer("Foydalanish: /run <dataset_id> [baseline|gbdt]")
        return
    dataset_id = int(parts[0])
    model_type = parts[1] if len(parts) > 1 and parts[1] in {"baseline", "gbdt"} else "gbdt"
    try:
        job = await api.run_job(str(message.chat.id), dataset_id, model_type)
        await message.answer(
            f"Job #{job['id']} yakunlandi: status={job['status']}, passed_gate={job['passed_gate']}"
        )
    except BackendBotError as exc:
        await message.answer(f"Xatolik: {exc.detail}")


@router.message(Command("status"))
async def cmd_status(message: Message, command: CommandObject, api: BackendBotClient):
    arg = (command.args or "").strip()
    if not arg.isdigit():
        await message.answer("Foydalanish: /status <job_id>")
        return
    try:
        job = await api.get_status(str(message.chat.id), int(arg))
        await message.answer(
            f"Job #{job['id']} ({job['model_type']}): status={job['status']}, gate={job['passed_gate']}"
        )
    except BackendBotError as exc:
        await message.answer(f"Xatolik: {exc.detail}")


@router.message(Command("alerts"))
async def cmd_alerts(message: Message, api: BackendBotClient):
    try:
        alerts = await api.get_alerts(str(message.chat.id))
        if not alerts:
            await message.answer("Hozircha ogohlantirishlar yo'q.")
            return
        lines = [f"[{a['severity'].upper()}] {a['message']}" for a in alerts]
        await message.answer("\n".join(lines))
    except BackendBotError as exc:
        await message.answer(f"Xatolik: {exc.detail}")


@router.message(Command("history"))
async def cmd_history(message: Message, api: BackendBotClient):
    try:
        jobs = await api.get_history(str(message.chat.id))
        if not jobs:
            await message.answer("Training tarixi bo'sh.")
            return
        lines = [
            f"- Job #{j['id']} ({j['model_type']}): {j['status']}, gate={j['passed_gate']}"
            for j in jobs
        ]
        await message.answer("\n".join(lines))
    except BackendBotError as exc:
        await message.answer(f"Xatolik: {exc.detail}")


@router.message(Command("report"))
async def cmd_report(message: Message, api: BackendBotClient):
    try:
        report = await api.get_report(str(message.chat.id))
        await message.answer(format_report_text(report))
    except BackendBotError as exc:
        await message.answer(f"Xatolik: {exc.detail}")


@router.message(Command("upload"))
async def cmd_upload(message: Message):
    await message.answer(
        "Telco Churn sxemasidagi .csv faylni chatga hujjat (Document) sifatida yuboring."
    )


@router.message(F.document)
async def handle_csv_document(message: Message, bot: Bot, api: BackendBotClient):
    doc = message.document
    if not doc or not doc.file_name or not doc.file_name.lower().endswith(".csv"):
        await message.answer("Faqat .csv formatidagi fayllar qabul qilinadi.")
        return
    file_info = await bot.get_file(doc.file_id)
    buf = await bot.download_file(file_info.file_path)
    content = buf.read()
    try:
        res = await api.upload_dataset(
            chat_id=str(message.chat.id),
            filename=doc.file_name,
            content=content,
        )
        await message.answer(
            f"Dataset yuklandi: #{res['id']} {res['dataset_id']} v{res['version']} ({res['row_count']} qator)"
        )
    except BackendBotError as exc:
        await message.answer(f"Xatolik: {exc.detail}")
