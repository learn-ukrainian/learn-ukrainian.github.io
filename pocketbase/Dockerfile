# Build the local-dev binary until an official release includes the x/net fix.
ARG PB_VERSION=0.43.1
FROM golang:1.27.5-alpine3.25@sha256:cf40e1b34de12ac6ed54971f02603801f1ae6071e4cf469d34af8b5f7ac5be3b AS build
ARG PB_VERSION
ARG PB_SOURCE_SHA256=a6311383176877baa4f2645b224e80de4effbb858963c7f1ea00ac5f00510bbc
ENV GOTOOLCHAIN=local GOSUMDB=sum.golang.org
WORKDIR /src
RUN wget -q -O pocketbase.zip "https://proxy.golang.org/ganigeorgiev.com/pocketbase/pocketbase/@v/v${PB_VERSION}.zip" \
    && printf '%s  %s\n' "${PB_SOURCE_SHA256}" pocketbase.zip | sha256sum -c - \
    && unzip -q pocketbase.zip \
    && cd "ganigeorgiev.com/pocketbase/pocketbase@v${PB_VERSION}" \
    && go mod edit -require=golang.org/x/net@v0.64.0 \
    && go mod download golang.org/x/net \
    && mkdir /out \
    && CGO_ENABLED=0 go build -mod=readonly -trimpath \
        -ldflags "-s -w -X ganigeorgiev.com/pocketbase/pocketbase.Version=${PB_VERSION}" \
        -o /out/pocketbase ./examples/base \
    && cp LICENSE.md CHANGELOG.md /out/

FROM alpine:3.25.1@sha256:deacde40308b959536d03736c06b3d40e090189155a25fe244ec5c606cf9dc2e
ARG PB_VERSION
COPY --from=build /out/ /usr/local/bin/
# The pinned Alpine image predates the BusyBox fix for CVE-2026-124747.
RUN apk add --no-cache 'busybox>=1.38.0-r12' 'busybox-binsh>=1.38.0-r12' 'ssl_client>=1.38.0-r12' \
    && addgroup -g 10001 pocketbase \
    && adduser -D -H -u 10001 -G pocketbase pocketbase \
    && mkdir /pb_data \
    && chown 10001:10001 /pb_data
USER 10001:10001
RUN test "$(pocketbase --version)" = "pocketbase version ${PB_VERSION}"
EXPOSE 8090
ENTRYPOINT ["pocketbase"]
