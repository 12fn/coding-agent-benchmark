# Source before any coding-bench install or run. Everything heavy lives on /models (root disk is ~97% full).
export CB=/models/bench/coding
export CB_SRC=/opt/model-bench/coding
export UV_CACHE_DIR=$CB/cache/uv
export PIP_CACHE_DIR=$CB/cache/pip
export npm_config_cache=$CB/cache/npm
export npm_config_prefix=$CB/npm
export GOPATH=$CB/cache/go
export GOMODCACHE=$CB/cache/go/mod
export GOCACHE=$CB/cache/go/build
export GOTOOLCHAIN=local
export CARGO_HOME=$CB/toolchains/cargo
export RUSTUP_HOME=$CB/toolchains/rustup
export GRADLE_USER_HOME=$CB/cache/gradle
export TMPDIR=$CB/cache/tmp
export XDG_CACHE_HOME=$CB/cache/xdg
export HF_HOME=/models/bench/cache/hf
export UV_LINK_MODE=copy
export UV_PYTHON_INSTALL_DIR=$CB/toolchains/uv-python
export DO_NOT_TRACK=1
export PATH=$CB/bin:$CB/npm/bin:$CB/toolchains/go/bin:$CB/toolchains/cargo/bin:$CB/toolchains/gradle/bin:$PATH
# Setup must stay within 6 cores.
export CB_CPUS=${CB_CPUS:-26-31}
export UV_CONCURRENT_INSTALLS=4 UV_CONCURRENT_BUILDS=2 MAKEFLAGS=-j6 GOMAXPROCS=6 CARGO_BUILD_JOBS=6
# Boost 1.83 headers + date_time (aider polyglot cpp meetup/gigasecond), extracted from Ubuntu debs, no root
export CMAKE_PREFIX_PATH=$CB/toolchains/boost/usr BOOST_ROOT=$CB/toolchains/boost/usr
export CPATH=$CB/toolchains/boost/usr/include LIBRARY_PATH=$CB/toolchains/boost/usr/lib/x86_64-linux-gnu
export LD_LIBRARY_PATH=$CB/toolchains/boost/usr/lib/x86_64-linux-gnu
