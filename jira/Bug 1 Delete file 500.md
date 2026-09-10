1. Загрузить файл через POST /files
2. Попытаться удалить файл через DELETE /files/{file_id}

Ошибка:
```
sqlalchemy.exc.IntegrityError: (sqlalchemy.dialects.postgresql.asyncpg.IntegrityError)
<class 'asyncpg.exceptions.ForeignKeyViolationError'>: update or delete on table "files" violates foreign key
constraint "alerts_file_id_fkey" on table "alerts"
```
