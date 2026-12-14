import os
import shutil
import uuid

from fastapi import UploadFile

from core.config import settings


class FileService:

    @staticmethod
    def _save(file: UploadFile, subfolder: str) -> str:
        folder = os.path.join(settings.upload_dir, subfolder)
        os.makedirs(folder, exist_ok=True)

        filename = f"{uuid.uuid4()}_{os.path.basename(file.filename or 'upload.csv')}"
        path = os.path.join(folder, filename)

        with open(path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        return path

    @staticmethod
    def save_bank_statement(file: UploadFile) -> str:
        return FileService._save(file, "bank_statements")

    @staticmethod
    def save_transaction_history(file: UploadFile) -> str:
        return FileService._save(file, "transaction_histories")
