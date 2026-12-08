FROM golang:1.27 AS builder
WORKDIR /src
RUN git init && git remote add origin https://github.com/prometheus/prometheus.git \
    && git fetch --depth=1 origin e2e28adeee2c5883d000fc82aca6008cfbf7e96d \
    && git checkout --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = e2e28adeee2c5883d000fc82aca6008cfbf7e96d
RUN curl --fail --silent --show-error --location \
    https://github.com/prometheus/prometheus/releases/download/v3.16.0/prometheus-web-ui-3.16.0.tar.gz -o /tmp/ui.tar.gz \
    && echo '000a45231f6dd22a5703218aad3ee11da125c8a44d1824a27670416c07531001  /tmp/ui.tar.gz' | sha256sum -c - \
    && tar -xzf /tmp/ui.tar.gz -C web/ui \
    && bash scripts/compress_assets.sh
RUN go get golang.org/x/net@v0.62.0 \
    && go mod verify \
    && mkdir -p /out \
    && CGO_ENABLED=0 go build -tags netgo,builtinassets -ldflags '-X github.com/prometheus/common/version.Version=3.16.0-patched1' -o /out/prometheus ./cmd/prometheus \
    && CGO_ENABLED=0 go build -tags netgo,builtinassets -ldflags '-X github.com/prometheus/common/version.Version=3.16.0-patched1' -o /out/promtool ./cmd/promtool \
    && go version -m /out/prometheus | grep -E 'golang.org/x/net[[:space:]]+v0[.]62[.]0[[:space:]]' \
    && go version -m /out/promtool | grep -E 'golang.org/x/net[[:space:]]+v0[.]62[.]0[[:space:]]'
FROM prom/prometheus:v3.16.0
COPY --from=builder /out/prometheus /bin/prometheus
COPY --from=builder /out/promtool /bin/promtool
USER nobody
