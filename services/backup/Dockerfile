FROM kampott/minio-init-prod@sha256:6d12a51608315297bd3d5e3743c4510dbeaf4db4bbec21fec6ad39060730eb19 AS mc

FROM postgres:17-alpine

RUN apk add --no-cache bash curl

COPY --from=mc /usr/bin/mc /usr/local/bin/mc
RUN chmod +x /usr/local/bin/mc

COPY backup.sh /usr/local/bin/backup.sh
COPY restore.sh /usr/local/bin/restore.sh
COPY minio-mirror.sh /usr/local/bin/minio-mirror.sh
COPY restore-test.sh /usr/local/bin/restore-test.sh
RUN chmod +x /usr/local/bin/backup.sh /usr/local/bin/restore.sh \
              /usr/local/bin/minio-mirror.sh /usr/local/bin/restore-test.sh

RUN mkdir -p /backups

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]