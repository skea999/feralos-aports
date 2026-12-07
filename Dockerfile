# FeralOS-aports CI/dev image — the same ursine ci/Containerfile pattern
# the feralos repo uses (Alpine 3.24, musl): ONE image, everything from the
# distro repositories, nothing from a foreign base image. Independent from
# the feralos repo: this file lives here, the aports checks (abuild builds,
# the verify-sources replay, the shellcheck gate) run here.
#
#   docker build -t feralos-aports-ci .
#   docker run --rm feralos-aports-ci sh -c 'apk --version && gitleaks version'
FROM alpine:3.24

# Everything the aports work needs that the 3.24 repositories ship
# (community is enabled by default). alpine-sdk = abuild + apk tools for
# the package builds; go stays for the pinned go-install tools below; the
# static-analysis suite + yamllint = the same gate tools the feralos image
# carries, so both repos lint with identical versions.
RUN apk add --no-cache \
    alpine-sdk bash ca-certificates curl git go nodejs npm \
    shellcheck typos editorconfig-checker taplo yamllint \
    && rm -rf /var/cache/apk/*

# Pinned Go-language tools: everything the Alpine repositories do not
# package comes from the LANGUAGE package manager, version-pinned (the
# ursine pattern: rustup/npm pins there, go install here). Versions pinned
# to the SAME releases the feralos image pins — identical lint/gate
# behavior across both repos. GOTOOLCHAIN=auto where the pinned module
# declares a newer go than the distro ships — the toolchain download
# happens once, inside this cached layer.
# gitleaks: module path = github.com/zricethezav/gitleaks/v8 (the repo
# moved, the module path did not).
ENV GOBIN=/usr/local/bin
RUN go install github.com/golangci/golangci-lint/cmd/golangci-lint@v1.64.8 \
  && GOTOOLCHAIN=auto go install golang.org/x/vuln/cmd/govulncheck@v1.7.0 \
  && go install github.com/zricethezav/gitleaks/v8@v8.30.1 \
  && golangci-lint version \
  && govulncheck -version \
  && gitleaks version

# Pinned npm tool: the docs lint (ursine pattern — npm registry for the
# one tool neither apk nor go covers).
RUN npm install -g --prefix /usr markdownlint-cli2@0.24.0 \
    && npm cache clean --force

WORKDIR /src

COPY . .

CMD ["bash"]
