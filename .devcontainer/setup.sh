#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:$HOME/.opencode/bin:$PATH"

# Mounted volumes start out owned by root; hand them to the container user
for dir in "$HOME/.claude" "$HOME/.codebuddy" "$HOME/.antigravity"; do
  if [ -d "$dir" ]; then
    sudo chown -R "$(id -u):$(id -g)" "$dir"
  fi
done

if ! command -v make >/dev/null 2>&1; then
  sudo apt-get update && sudo apt-get install -y make
fi

opencode_version="2.2.5"
current_opencode="$(opencode --version 2>/dev/null || true)"
case "$current_opencode" in
  *"v${opencode_version}"*|*" ${opencode_version}"|"${opencode_version}") ;;
  *)
    if ! curl -fsSL https://opencode.ai/v2/install | bash -s -- --version "$opencode_version"; then
      echo "WARN: opencode v${opencode_version} install failed; continuing" >&2
    fi
    ;;
esac

if ! command -v claude >/dev/null 2>&1; then
  if ! curl -fsSL https://claude.ai/install.sh | bash; then
    echo "WARN: claude install failed; continuing" >&2
  fi
fi

if ! command -v codebuddy >/dev/null 2>&1; then
  if ! curl -fsSL https://www.codebuddy.cn/cli/install.sh | bash; then
    echo "WARN: codebuddy install failed; continuing" >&2
  fi
fi

if ! command -v agy >/dev/null 2>&1; then
  if ! curl -fsSL https://antigravity.google/cli/install.sh | bash; then
    echo "WARN: antigravity (agy) install failed; continuing" >&2
  fi
fi

# Git identity comes from the host: VS Code Dev Containers copies the host's
# ~/.gitconfig into the container. Nothing personal is kept in this repo.
if [ -z "$(git config --get user.email)" ] || [ -z "$(git config --get user.name)" ]; then
  echo "WARN: git user.name or user.email is not set; set them in your host ~/.gitconfig" >&2
  echo "      (or: git config --global user.email <you>@users.noreply.github.com)" >&2
fi

# Drop the host's general credential helper (a Windows path that doesn't exist here).
git config --global --unset-all credential.helper || true

# Let git use the read-only agent token, so fetch and pull work on private repos.
# Pushes are still refused, because the token has no write access.
git config --global --unset-all credential.https://github.com.helper || true
git config --global credential.https://github.com.helper ""
git config --global --add credential.https://github.com.helper '!gh auth git-credential'

if [ -f Makefile ] && grep -q '^hooks:' Makefile; then make hooks; fi
echo "Setup complete"