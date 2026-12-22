# Runtime layer for lib/sbx.py: everything else (venvs, node, go, rust, jdk) is mounted read-only from /models.
FROM ubuntu:24.04
RUN apt-get update -qq \
 && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
      ca-certificates git python3 gcc g++ make libc6-dev socat ripgrep procps file less tmux curl libgomp1 libxcb1 tzdata >/dev/null \
 && rm -rf /var/lib/apt/lists/* /var/cache/apt/* /usr/share/doc/* \
 && groupadd -g 64000 bench && useradd -u 64000 -g 64000 -M -d /work/home -s /bin/bash bench \
 && git config --system --add safe.directory '*' \
 && git config --system user.name bench && git config --system user.email bench@local \
 && find / -xdev -perm /6000 -type f -exec chmod a-s {} +
