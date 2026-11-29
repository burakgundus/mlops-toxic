# syntax=docker/dockerfile:1
FROM debian:bookworm-slim

# The archived community release remains available as an upstream GitHub asset.
ADD --chmod=0755 --checksum=sha256:7c5bd8512c6e966455b1d198209358b2d191c77a83ab377c4073281065fb855f https://github.com/minio/minio/releases/download/RELEASE.2025-09-07T16-13-09Z/minio.linux-amd64.RELEASE.2025-09-07T16-13-09Z /usr/local/bin/minio

ENV MINIO_BROWSER=off
EXPOSE 9000
ENTRYPOINT ["/usr/local/bin/minio"]
CMD ["server", "/data"]
