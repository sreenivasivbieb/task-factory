FROM node:24-slim@sha256:873f586f3794f52281bd039bf02c048a0be08fde619338f9941bad1eb6b34530
USER root
RUN command -v git >/dev/null 2>&1 || (apt-get update -qq && apt-get install -y -qq --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*) || apk add --no-cache git || yum install -y git
RUN id factory >/dev/null 2>&1 || useradd -m -u 10001 factory 2>/dev/null || adduser -D -u 10001 factory 2>/dev/null || true
WORKDIR /repo
ADD repo.tar /repo/
RUN git init -q && git add -A && git -c user.name=factory -c user.email=factory@localhost -c commit.gpgsign=false commit -q --allow-empty -m base && git tag factory-base && mkdir -p .factory && printf '%s\n' .factory/ node_modules/ dist/ coverage/ >> .git/info/exclude
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /tmp/nub.tgz https://github.com/nubjs/nub/releases/download/v0.8.3/nub-linux-x64.tar.gz && echo '249b064916db290c53de5bc1721a1dd78cf82e0f951f320782598b477cad7af9  /tmp/nub.tgz' | sha256sum -c - && mkdir -p /opt/nub && tar -xzf /tmp/nub.tgz -C /opt/nub && rm /tmp/nub.tgz && ln -sf /opt/nub/bin/nub /usr/local/bin/nub && nub --version
RUN nub install --frozen-lockfile
RUN (id factory >/dev/null 2>&1 && chown -R factory /repo) || true
CMD ["/bin/bash"]
