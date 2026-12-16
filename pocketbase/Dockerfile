# Pinned PocketBase binary for the local-dev compose target (see README.md).
FROM alpine:3.25.1@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
ARG PB_VERSION=0.43.1
ARG PB_SHA256=1e36956cd0bffa047fc62974cb42d190964eb33658952c9dbf9bd3aa3d5b3d2f
RUN wget -q -O /tmp/pb.zip "https://ganigeorgiev.com/meta/pocketbase/pocketbase/download/v${PB_VERSION}/pocketbase_${PB_VERSION}_linux_amd64.zip" \
    && printf '%s  %s\n' "${PB_SHA256}" /tmp/pb.zip | sha256sum -c - \
    && unzip /tmp/pb.zip -d /usr/local/bin \
    && rm /tmp/pb.zip \
    && addgroup -g 10001 pocketbase \
    && adduser -D -H -u 10001 -G pocketbase pocketbase \
    && mkdir /pb_data \
    && chown 10001:10001 /pb_data
USER 10001:10001
EXPOSE 8090
ENTRYPOINT ["pocketbase"]
