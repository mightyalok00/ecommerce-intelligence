FROM golang:1.27 AS builder
WORKDIR /src
RUN git init && git remote add origin https://github.com/prometheus/alertmanager.git \
    && git fetch --depth=1 origin cc2a702d3833dcdb115465827b2820cdef8a0a38 \
    && git checkout --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = cc2a702d3833dcdb115465827b2820cdef8a0a38
RUN curl --fail --silent --show-error --location \
    https://github.com/prometheus/alertmanager/releases/download/v0.35.1/alertmanager-web-ui-0.35.1.tar.gz -o /tmp/ui.tar.gz \
    && echo 'c1d5fc13bcfe8acac52993ce77378f60507c04a933182feb99524f948d6b1dd4  /tmp/ui.tar.gz' | sha256sum -c - \
    && tar -xzf /tmp/ui.tar.gz -C ui/app \
    && test -d ui/app/dist
RUN go get golang.org/x/net@v0.62.0 \
    && go mod verify \
    && mkdir -p /out \
    && CGO_ENABLED=0 go build -tags netgo -ldflags '-X github.com/prometheus/common/version.Version=0.35.1-patched1' -o /out/alertmanager ./cmd/alertmanager \
    && CGO_ENABLED=0 go build -tags netgo -ldflags '-X github.com/prometheus/common/version.Version=0.35.1-patched1' -o /out/amtool ./cmd/amtool \
    && go version -m /out/alertmanager | grep -E 'golang.org/x/net[[:space:]]+v0[.]62[.]0[[:space:]]' \
    && go version -m /out/amtool | grep -E 'golang.org/x/net[[:space:]]+v0[.]62[.]0[[:space:]]'
FROM prom/alertmanager:v0.35.1
COPY --from=builder /out/alertmanager /bin/alertmanager
COPY --from=builder /out/amtool /bin/amtool
USER nobody
