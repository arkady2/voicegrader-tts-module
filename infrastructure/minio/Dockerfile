FROM golang@sha256:79390b5e5af9ee6e7b1173ee3eac7fadf6751a545297672916b59bfa0ecf6f71 AS builder

WORKDIR /src

RUN git init     && git remote add origin https://github.com/minio/minio.git     && git fetch --depth 1 origin refs/tags/RELEASE.2025-04-22T22-12-26Z     && git checkout --detach FETCH_HEAD     && test "$(git rev-parse HEAD)" = "0d7408fc9969caf07de6a8c3a84f9fbb10a6739e"

ENV CGO_ENABLED=0     GOTOOLCHAIN=local

RUN go mod download     && go mod verify

RUN go build     -mod=readonly     -trimpath     -o /out/minio .

FROM debian@sha256:8fc23199a66929a35c183c2592c022cd5a99f07fd512fc0e1b9cee4b7329fe2c

COPY --from=builder /out/minio /usr/local/bin/minio

EXPOSE 9000 9001

ENTRYPOINT ["/usr/local/bin/minio"]

CMD ["server", "/data", "--console-address", ":9001"]
