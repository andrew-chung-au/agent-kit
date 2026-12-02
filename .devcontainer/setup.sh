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
case "$(opencode --version 2>/dev/null || true)" in
  *"v${opencode_version}") ;;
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
  # Replace the installer URL/command below with your exact Antigravity CLI install command if different
  if ! curl -fsSL https://antigravity.google/install.sh | bash; then
    echo "WARN: antigravity (agy) install failed; continuing" >&2
  fi
fi

git config --global user.name "Andrew Chung"
git config --global user.email "177896104+andrew-chung-au@users.noreply.github.com"

# Let git use the read-only agent token, so fetch and pull work on private repos.
# Pushes are still refused, because the token has no write access.
git config --global credential.https://github.com.helper ""
git config --global --add credential.https://github.com.helper '!gh auth git-credential'

if [ -f Makefile ] && grep -q '^hooks:' Makefile; then make hooks; fi
echo "Setup complete"