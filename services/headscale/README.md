# Сервер для шифрованного соединения

Контейнер headscale работает под пользователем с UID 1000 и должен сам создать файл базы данных и ключ noise в `headscale/lib`:

```bash
mkdir -p headscale/lib headplane/lib
chown -R 1000:1000 headscale/lib headplane/lib
```
