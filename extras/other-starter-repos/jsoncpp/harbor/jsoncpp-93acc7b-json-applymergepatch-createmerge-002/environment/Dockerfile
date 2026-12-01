FROM debian:bookworm-slim@sha256:e67eeead736ff7bbe258ef088bff683635c561b1fcfefad0806c1df4ab49ce0e
USER root
RUN command -v git >/dev/null 2>&1 || (apt-get update -qq && apt-get install -y -qq --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*) || apk add --no-cache git || yum install -y git
RUN id factory >/dev/null 2>&1 || useradd -m -u 10001 factory 2>/dev/null || adduser -D -u 10001 factory 2>/dev/null || true
WORKDIR /repo
ADD repo.tar /repo/
RUN git init -q && git add -A && git -c user.name=factory -c user.email=factory@localhost -c commit.gpgsign=false commit -q --allow-empty -m base && git tag factory-base && mkdir -p .factory && printf '%s\n' .factory/ build/ >> .git/info/exclude
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends cmake g++ make python3 && rm -rf /var/lib/apt/lists/*
RUN cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_STATIC_LIBS=ON -DJSONCPP_WITH_TESTS=ON >/dev/null && cmake --build build -j2 >/dev/null
RUN (id factory >/dev/null 2>&1 && chown -R factory /repo) || true
CMD ["/bin/bash"]
