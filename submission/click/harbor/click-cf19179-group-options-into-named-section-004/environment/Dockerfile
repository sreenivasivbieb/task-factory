FROM python:3.11-slim@sha256:61e01f72680f86a5279ad510818ab7b2ee9f049822589d4e34e33e044360356c
USER root
RUN command -v git >/dev/null 2>&1 || (apt-get update -qq && apt-get install -y -qq --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/*) || apk add --no-cache git || yum install -y git
RUN id factory >/dev/null 2>&1 || useradd -m -u 10001 factory 2>/dev/null || adduser -D -u 10001 factory 2>/dev/null || true
WORKDIR /repo
ADD repo.tar /repo/
RUN git init -q && git add -A && git -c user.name=factory -c user.email=factory@localhost -c commit.gpgsign=false commit -q --allow-empty -m base && git tag factory-base && mkdir -p .factory && printf '%s\n' .factory/ '*.egg-info/' __pycache__/ '*.pyc' .pytest_cache/ .venv/ >> .git/info/exclude
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends less && rm -rf /var/lib/apt/lists/*
RUN pip install -q -e .
RUN pip install -q pytest==9.2.0
RUN (id factory >/dev/null 2>&1 && chown -R factory /repo) || true
CMD ["/bin/bash"]
