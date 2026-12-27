#!/usr/bin/env bash
# Checkpoint 1 only. Run from the AI Black Box root in a clean process environment.
set -euo pipefail
umask 077
m3=0fa3b0f67a5c9f6446741c028457725c47f71360
root=${1:?Supply the empty temporary demo directory}
[[ $root =~ ^(/tmp|/home/[^/]+)/aibb-shipping\.[[:alnum:]]{8}$ && -d $root && -O $root &&
   ! -L $root && $(stat -c %a "$root") == 700 && -z $(ls -A "$root") ]] ||
    { echo "Use a fresh private demo directory." >&2; exit 2; }
export HOME="$root/home" GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
mkdir "$HOME" "$root/tool" "$root/repo"
[[ $(git rev-parse --verify "$m3^{commit}") == "$m3" ]]
git archive "$m3" -- aibb scripts | tar -x -C "$root/tool"
# M3 checks the repository's own release workflow. Keep its four real privacy modules.
git archive "$m3" -- aibb scripts tests/__init__.py tests/fixtures/clamp \
    tests/test_capture.py tests/test_session_import.py tests/test_pack.py \
    tests/test_release_summary.py | tar -x -C "$root/repo"
printf 'Tool revision %s\n' "$m3"

cd "$root/repo"
git init -q --template= -b main
[[ $(git rev-parse --show-toplevel) == "$root/repo" ]]
git config --local user.name "Shipping demo"
git config --local user.email "demo@example.invalid"
cat > shipping.py <<'PY'
"""Standard shipping for a small online shop. All amounts are integer cents."""


def shipping_fee(subtotal_cents):
    if subtotal_cents < 0:
        raise ValueError("Negative subtotal")
    return 499
PY
cat > tests/test_shipping.py <<'PY'
import unittest

from shipping import shipping_fee


class ShippingTests(unittest.TestCase):
    def test_small_order_costs_499_cents(self):
        self.assertEqual(shipping_fee(2500), 499)

    def test_negative_subtotal_is_invalid(self):
        with self.assertRaises(ValueError):
            shipping_fee(-1)
PY
python3 -B -m unittest -v tests.test_shipping
git add -- shipping.py tests aibb scripts
git commit -qm 'Baseline shop with flat-rate standard shipping and M3 verification fixtures'
[[ -z $(git status --porcelain) ]]
git rev-parse HEAD > "$root/base"
printf 'Baseline %s\n' "$(cat "$root/base")"
python3 -B -c 'from shipping import shipping_fee; print("Fee at 5000 cents =", shipping_fee(5000), "cents")'
echo 'Demo checkout clean'

cd "$root/tool"
echo 'Initializing isolated recorder'
python3 -B -m aibb --state-dir "$root/state" init
[[ -f $root/state/evidence.sqlite3 && ! -e $HOME/.aibb-trust ]]
echo 'Checkpoint 1 complete · isolated store · no enrollment'
