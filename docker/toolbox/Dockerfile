# Every command-line engine of the tutorial in one image.
FROM julia:1.11.6-bookworm AS julia

FROM ubuntu:24.04
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      ca-certificates curl grep sed gawk perl ripgrep sqlite3 \
      python3 python3-venv openjdk-21-jdk-headless nodejs \
 && rm -rf /var/lib/apt/lists/*
COPY --from=julia /usr/local/julia /usr/local/julia
RUN ln -s /usr/local/julia/bin/julia /usr/local/bin/julia
RUN python3 -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir google-re2 regex
ARG JENA_VERSION=6.4.0
RUN set -eux; cd /opt; \
    url="https://archive.apache.org/dist/jena/binaries/apache-jena-$JENA_VERSION.tar.gz"; \
    curl -fsSL "$url" -o jena.tgz; \
    echo "$(curl -fsSL "$url.sha512" | cut -d' ' -f1)  jena.tgz" | sha512sum -c -; \
    mkdir jena; tar -xzf jena.tgz -C jena --strip-components=1; rm jena.tgz
ENV PATH=/opt/venv/bin:/opt/jena/bin:$PATH LANG=C.UTF-8
WORKDIR /work
CMD ["sleep", "infinity"]
