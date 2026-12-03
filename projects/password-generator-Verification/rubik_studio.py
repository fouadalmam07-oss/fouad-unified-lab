python rubik_studio.py
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
محاكي مكعب روبيك ثلاثي الأبعاد في الطرفية (Termux)
- وضع اللعبة: تحريك حقيقي للأوجه والأطراف، خلط، تراجع/إعادة، وحل تلقائي سريع
- وضع التشفير: تشفير وفك تشفير النصوص عبر مكعب روبيك مع عرض الخطوات
"""

import os
import sys
import time
import random
from copy import deepcopy
from colorama import init, Fore, Back, Style

init(autoreset=True)

FACE_COLORS = {
    "U": Back.WHITE + Fore.BLACK,     # أبيض (فوق)
    "D": Back.YELLOW + Fore.BLACK,    # أصفر (تحت)
    "F": Back.GREEN + Fore.BLACK,     # أخضر (أمام)
    "B": Back.BLUE + Fore.WHITE,      # أزرق (خلف)
    "R": Back.RED + Fore.WHITE,       # أحمر (يمين)
    "L": Back.MAGENTA + Fore.WHITE,   # برتقالي/أرجواني (شمال)
}

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%&*"


def parse_moves(move_input):
    """تحويل سلسلة مثل: R U R' U2 إلى قائمة حركات نظيفة."""
    if isinstance(move_input, list):
        return move_input
    tokens = move_input.replace(",", " ").split()
    moves = []
    for tok in tokens:
        t = tok.strip().upper()
        if not t:
            continue
        base = t[0]
        mod = t[1:] if len(t) > 1 else ""
        if base in "RLUDFB" and mod in ("", "'", "2"):
            moves.append(base + mod)
        else:
            raise ValueError(f"حركة غير صالحة: {tok}")
    return moves


def invert_move(move):
    """عكس حركة واحدة (R <-> R' ، و R2 تبقى R2)."""
    if move.endswith("'"):
        return move[0]
    if move.endswith("2"):
        return move
    return move + "'"


class RubikCube:
    def __init__(self):
        self.reset()

    def reset(self):
        self.faces = {
            "U": [["U"] * 3 for _ in range(3)],
            "D": [["D"] * 3 for _ in range(3)],
            "F": [["F"] * 3 for _ in range(3)],
            "B": [["B"] * 3 for _ in range(3)],
            "R": [["R"] * 3 for _ in range(3)],
            "L": [["L"] * 3 for _ in range(3)],
        }
        self.move_log = []
        self.redo_log = []

    def clone(self):
        c = RubikCube()
        c.faces = deepcopy(self.faces)
        c.move_log = list(self.move_log)
        c.redo_log = list(self.redo_log)
        return c

    def is_solved(self):
        for grid in self.faces.values():
            target = grid[0][0]
            for row in grid:
                for cell in row:
                    if cell != target:
                        return False
        return True

    def _rot_cw(self, face):
        f = self.faces[face]
        self.faces[face] = [
            [f[2][0], f[1][0], f[0][0]],
            [f[2][1], f[1][1], f[0][1]],
            [f[2][2], f[1][2], f[0][2]],
        ]

    def _rot_ccw(self, face):
        f = self.faces[face]
        self.faces[face] = [
            [f[0][2], f[1][2], f[2][2]],
            [f[0][1], f[1][1], f[2][1]],
            [f[0][0], f[1][0], f[2][0]],
        ]

    def _get_col(self, face, col_idx):
        return [self.faces[face][r][col_idx] for r in range(3)]

    def _set_col(self, face, col_idx, vals):
        for r in range(3):
            self.faces[face][r][col_idx] = vals[r]

    def _step_cw(self, base):
        if base == "U":
            self._rot_cw("U")
            tmp = self.faces["F"][0][:]
            self.faces["F"][0] = self.faces["R"][0][:]
            self.faces["R"][0] = self.faces["B"][0][:]
            self.faces["B"][0] = self.faces["L"][0][:]
            self.faces["L"][0] = tmp

        elif base == "D":
            self._rot_cw("D")
            tmp = self.faces["F"][2][:]
            self.faces["F"][2] = self.faces["L"][2][:]
            self.faces["L"][2] = self.faces["B"][2][:]
            self.faces["B"][2] = self.faces["R"][2][:]
            self.faces["R"][2] = tmp

        elif base == "R":
            self._rot_cw("R")
            tmp = self._get_col("U", 2)
            self._set_col("U", 2, self._get_col("F", 2))
            self._set_col("F", 2, self._get_col("D", 2))
            self._set_col("D", 2, list(reversed(self._get_col("B", 0))))
            self._set_col("B", 0, list(reversed(tmp)))

        elif base == "L":
            self._rot_cw("L")
            tmp = self._get_col("U", 0)
            self._set_col("U", 0, list(reversed(self._get_col("B", 2))))
            self._set_col("B", 2, list(reversed(self._get_col("D", 0))))
            self._set_col("D", 0, self._get_col("F", 0))
            self._set_col("F", 0, tmp)

        elif base == "F":
            self._rot_cw("F")
            tmp = self.faces["U"][2][:]
            self.faces["U"][2] = list(reversed(self._get_col("L", 2)))
            self._set_col("L", 2, self.faces["D"][0][:])
            self.faces["D"][0] = list(reversed(self._get_col("R", 0)))
            self._set_col("R", 0, tmp)

        elif base == "B":
            self._rot_cw("B")
            tmp = self.faces["U"][0][:]
            self.faces["U"][0] = self._get_col("R", 2)
            self._set_col("R", 2, list(reversed(self.faces["D"][2])))
            self.faces["D"][2] = self._get_col("L", 0)
            self._set_col("L", 0, list(reversed(tmp)))

    def apply_move(self, move_input, record=True):
        moves = parse_moves(move_input)
        for m in moves:
            base = m[0]
            mod = m[1:] if len(m) > 1 else ""
            times = 2 if mod == "2" else (3 if mod == "'" else 1)
            for _ in range(times):
                self._step_cw(base)
            if record:
                self.move_log.append(m)
                self.redo_log.clear()

    def undo(self):
        if not self.move_log:
            return None
        last = self.move_log.pop()
        self.redo_log.append(last)
        self.apply_move(invert_move(last), record=False)
        return last

    def redo(self):
        if not self.redo_log:
            return None
        nxt = self.redo_log.pop()
        self.move_log.append(nxt)
        self.apply_move(nxt, record=False)
        return nxt

    def fast_solve(self):
        """حل سريع عبر عكس سجل الحركات المسجلة."""
        if self.is_solved():
            self.move_log.clear()
            self.redo_log.clear()
            return []
        rev_moves = [invert_move(m) for m in reversed(self.move_log)]
        for rm in rev_moves:
            self.apply_move(rm, record=False)
        self.move_log.clear()
        self.redo_log.clear()
        return rev_moves


def render_cube_3d(cube):
    """عرض ثلاثي الأبعاد (U, F, R) + ملخص الأوجه الستة."""
    u = cube.faces["U"]
    f = cube.faces["F"]
    r = cube.faces["R"]

    def box(ch):
        return FACE_COLORS.get(ch, "") + f" {ch} " + Style.RESET_ALL

    lines = [
        "          " + "".join(box(c) for c in u[0]),
        "        " + "".join(box(c) for c in u[1]),
        "      " + "".join(box(c) for c in u[2]),
    ]
    for i in range(3):
        left_part = "".join(box(c) for c in f[i])
        right_part = "".join(box(c) for c in r[i])
        lines.append("      " + left_part + " " + right_part)

    lines.append("")
    for face_name in ("B", "L", "D"):
        row_str = []
        for row in cube.faces[face_name]:
            row_str.append("".join(box(c) for c in row))
        lines.append(f"  {face_name}: " + " | ".join(row_str))

    return "\n".join(lines)


def cipher_encrypt(text, key_moves, cube):
    """تشفير نص باستخدام حركات مكعب روبيك وإرجاع الناتج والخطوات."""
    moves = parse_moves(key_moves) if key_moves.strip() else ["R", "U", "R'", "U'"]
    work_cube = cube.clone()
    shift_sum = 0
    steps = [
        f"المفتاح (حركات المكعب): {' '.join(moves)}",
        f"النص الأصلي: {text}",
    ]
    for idx, m in enumerate(moves, start=1):
        work_cube.apply_move(m, record=False)
        shift_sum += sum(ord(ch) for ch in m) * idx
        steps.append(f"خطوة حركة {idx} ({m}) -> مجموع الإزاحة التراكمي = {shift_sum}")

    out_chars = []
    for i, ch in enumerate(text):
        up = ch.upper()
        if up in ALPHABET:
            p = ALPHABET.index(up)
            c_idx = (p + shift_sum + i * len(moves)) % len(ALPHABET)
            enc_ch = ALPHABET[c_idx]
            out_chars.append(enc_ch)
            steps.append(f"حرف '{up}' ({p}) + ({shift_sum} + {i * len(moves)}) mod {len(ALPHABET)} -> '{enc_ch}'")
        else:
            out_chars.append(ch)

    cipher_text = "".join(out_chars)
    steps.append(f"الناتج المشفر النهائي: {cipher_text}")
    return cipher_text, "\n".join(steps)


def cipher_decrypt(cipher_text, key_moves, cube):
    """فك تشفير نص شُفّر بنفس دالة cipher_encrypt."""
    moves = parse_moves(key_moves) if key_moves.strip() else ["R", "U", "R'", "U'"]
    work_cube = cube.clone()
    shift_sum = 0
    for idx, m in enumerate(moves, start=1):
        work_cube.apply_move(m, record=False)
        shift_sum += sum(ord(ch) for ch in m) * idx

    out_chars = []
    for i, ch in enumerate(cipher_text):
        up = ch.upper()
        if up in ALPHABET:
            c_idx = ALPHABET.index(up)
            p_idx = (c_idx - (shift_sum + i * len(moves))) % len(ALPHABET)
            out_chars.append(ALPHABET[p_idx])
        else:
            out_chars.append(ch)

    return "".join(out_chars)


def clear_screen():
    os.system("clear" if os.name != "nt" else "cls")


def run_app():
    cube = RubikCube()
    mode = "play"  # play أو cipher
    last_cipher_output = ""
    last_cipher_steps = ""
    last_key_moves = "R U R' U'"

    while True:
        clear_screen()
        print(Fore.CYAN + "=" * 54)
        print(Fore.CYAN + "   استوديو مكعب روبيك 3D (لعبة + تشفير) — Termux")
        print(Fore.CYAN + "=" * 54)
        mode_label = "🎮 وضع اللعبة" if mode == "play" else "🔐 وضع التشفير"
        solved_label = "محلول ✅" if cube.is_solved() else "مخلوط ❌"
        print(Fore.YELLOW + f"الوضع الحالي: {mode_label} | الحركات: {len(cube.move_log)} | الحالة: {solved_label}\n")
        print(render_cube_3d(cube))
        print()

        if mode == "play":
            print(Fore.GREEN + "أوامر اللعبة:")
            print("  حركات: R, L, U, D, F, B (مثال: R U R' U' أو U2)")
            print("  scramble : خلط عشوائي | solve : حل تلقائي سريع")
            print("  undo / redo : تراجع / إعادة | reset : إعادة ضبط")
            print("  cipher : الانتقال إلى وضع التشفير | quit : خروج")
        else:
            print(Fore.GREEN + "أوامر التشفير:")
            print("  enc <النص> | <حركات المفتاح>   (مثال: enc FOUAD | R U R' U')")
            print("  dec <النص المشفر> | <حركات المفتاح>")
            print("  steps : عرض خطوات آخر عملية تشفير")
            print("  play : العودة إلى وضع اللعبة | quit : خروج")

        try:
            raw = input(Fore.CYAN + "\nأدخل الأمر: " + Style.RESET_ALL).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nإلى اللقاء!")
            break

        if not raw:
            continue

        low = raw.lower()
        if low in ("q", "quit", "exit"):
            print(Fore.GREEN + "تم الخروج بنجاح.")
            break
        elif low == "cipher":
            mode = "cipher"
            continue
        elif low == "play":
            mode = "play"
            continue

        if mode == "play":
            if low == "scramble":
                pool = ["R", "R'", "R2", "L", "L'", "L2", "U", "U'", "U2", "D", "D'", "D2", "F", "F'", "F2", "B", "B'", "B2"]
                seq = [random.choice(pool) for _ in range(16)]
                cube.apply_move(" ".join(seq))
                print(Fore.YELLOW + "تم الخلط: " + " ".join(seq))
                time.sleep(1)
            elif low == "solve":
                sol = cube.fast_solve()
                print(Fore.GREEN + ("تم الحل السريع! الحركات العكسية: " + " ".join(sol) if sol else "المكعب محلول بالفعل."))
                input("اضغط Enter للمتابعة...")
            elif low == "undo":
                undone = cube.undo()
                if not undone:
                    print(Fore.RED + "لا توجد حركات للتراجع.")
                    time.sleep(0.8)
            elif low == "redo":
                redone = cube.redo()
                if not redone:
                    print(Fore.RED + "لا توجد حركات للإعادة.")
                    time.sleep(0.8)
            elif low == "reset":
                cube.reset()
                print(Fore.GREEN + "تمت إعادة ضبط المكعب.")
                time.sleep(0.8)
            else:
                try:
                    cube.apply_move(raw)
                except ValueError as err:
                    print(Fore.RED + str(err))
                    time.sleep(1)
        else:
            if low == "steps":
                print(Fore.WHITE + "\n" + (last_cipher_steps or "لا توجد خطوات محفوظة بعد."))
                input("\nاضغط Enter للمتابعة...")
            elif low.startswith("enc "):
                payload = raw[4:].strip()
                parts = payload.split("|", 1)
                plain = parts[0].strip()
                kmoves = parts[1].strip() if len(parts) > 1 else last_key_moves
                try:
                    last_key_moves = kmoves
                    last_cipher_output, last_cipher_steps = cipher_encrypt(plain, kmoves, cube)
                    cube.apply_move(kmoves)
                    print(Fore.GREEN + f"\nالناتج المشفر: {last_cipher_output}")
                    print(Fore.WHITE + "\n" + last_cipher_steps)
                except ValueError as err:
                    print(Fore.RED + str(err))
                input("\nاضغط Enter للمتابعة...")
            elif low.startswith("dec "):
                payload = raw[4:].strip()
                parts = payload.split("|", 1)
                ctext = parts[0].strip()
                kmoves = parts[1].strip() if len(parts) > 1 else last_key_moves
                try:
                    last_key_moves = kmoves
                    plain_out = cipher_decrypt(ctext, kmoves, cube)
                    print(Fore.GREEN + f"\nالنص الأصلي بعد فك التشفير: {plain_out}")
                except ValueError as err:
                    print(Fore.RED + str(err))
                input("\nاضغط Enter للمتابعة...")
            else:
                print(Fore.RED + "أمر غير معروف في وضع التشفير. اكتب enc أو dec أو steps أو play.")
                time.sleep(1)


if __name__ == "__main__":
    if not sys.stdout.isatty():
        print("تنبيه: يُفضّل التشغيل داخل طرفية تفاعلية مثل Termux.")
    run_app()
cd ~/password-generator-Verification
git add password.html && git commit -m "Update password.html" && git push

cd ~/password-generator-Verification
cat << 'EOF' > password.html
<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>استوديو كلمات المرور والتشفير المتكامل</title>
  <style>
    :root {
      --bg: #0b1120; --card: #151f32; --card-2: #1e293b;
      --accent: #3b82f6; --accent-hover: #2563eb; --green: #10b981;
      --text: #f8fafc; --muted: #94a3b8; --border: #334155;
    }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body { margin: 0; padding: 16px; background: var(--bg); color: var(--text); line-height: 1.65; }
    .container { max-width: 780px; margin: 0 auto; }
    header { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; margin-bottom: 14px; }
    h1 { font-size: 1.35rem; margin: 0; color: #60a5fa; }
    .header-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
    .icon-btn {
      background: var(--card-2); color: var(--text); border: 1px solid var(--border);
      padding: 6px 12px; border-radius: 8px; cursor: pointer; font-size: 0.9rem; text-decoration: none;
    }
    .search-bar-wrap { display: none; margin-bottom: 14px; background: var(--card); padding: 10px; border-radius: 10px; border: 1px solid var(--accent); }
    .search-bar-wrap.open { display: block; }
    .tabs { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin-bottom: 16px; }
    .tab-btn { background: var(--card); color: var(--muted); border: 1px solid var(--border); padding: 10px 6px; border-radius: 10px; cursor: pointer; font-weight: bold; font-size: 0.85rem; }
    .tab-btn.active { background: var(--accent); color: #fff; border-color: var(--accent); }
    .panel { display: none; background: var(--card); padding: 18px; border-radius: 14px; border: 1px solid var(--border); }
    .panel.active { display: block; }
    label { display: block; margin-top: 12px; margin-bottom: 6px; font-size: 0.92rem; color: #cbd5e1; }
    input[type="text"], input[type="number"], select {
      width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid var(--border);
      background: var(--bg); color: var(--text); font-size: 1rem;
    }
    .output-box {
      background: var(--bg); border: 1px solid var(--accent); padding: 12px;
      border-radius: 10px; font-family: monospace; font-size: 1.05rem;
      word-break: break-all; margin: 10px 0 12px; min-height: 48px; color: #38bdf8;
      direction: ltr; text-align: left; max-height: 220px; overflow-y: auto;
    }
    .steps-box {
      background: var(--bg); border: 1px solid #475569; padding: 14px;
      border-radius: 10px; font-family: monospace; font-size: 0.9rem;
      white-space: pre-wrap; word-break: break-word; margin: 10px 0 8px;
      min-height: 90px; color: #f1f5f9; direction: ltr; text-align: left;
      max-height: 360px; overflow-y: auto; line-height: 1.65;
    }
    .row { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }
    .row > * { flex: 1; }
    .mode-switch { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 10px; }
    .mode-btn {
      padding: 10px; border-radius: 10px; border: 1px solid var(--border);
      background: var(--card-2); color: var(--muted); font-weight: bold; cursor: pointer;
    }
    .mode-btn.active { background: #1d4ed8; color: #fff; border-color: #60a5fa; }
    .dim-builder { display: flex; align-items: center; gap: 8px; direction: ltr; margin-top: 6px; }
    .dim-builder input[type="number"] { width: 82px; text-align: center; font-weight: bold; }
    .mul-sign { font-size: 1.35rem; font-weight: bold; color: #60a5fa; user-select: none; }
    .quick-dims { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px; direction: ltr; }
    .quick-dims button { background: var(--card-2); color: var(--text); border: 1px solid var(--border); padding: 6px 10px; border-radius: 8px; cursor: pointer; font-weight: bold; }
    .face-dim-list { display: grid; gap: 8px; margin-top: 8px; }
    .face-dim-card {
      background: var(--card-2); padding: 10px 12px; border-radius: 10px; border: 1px solid var(--border);
      display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
    }
    .face-toggle { display: flex; align-items: center; gap: 8px; font-weight: bold; font-size: 0.92rem; cursor: pointer; }
    .dim-pair { display: flex; align-items: center; gap: 6px; direction: ltr; }
    .dim-pair input[type="number"] { width: 68px; padding: 7px 8px; text-align: center; font-weight: bold; }

    /* 3D Rubik Cube */
    .cube-stage-wrap {
      margin-top: 14px; background: var(--bg); border: 1px solid var(--accent);
      border-radius: 14px; padding: 18px 12px; text-align: center;
    }
    .lock-bar { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; margin-bottom: 8px; }
    .lock-btn {
      background: #172554; color: #93c5fd; border: 1px solid #3b82f6;
      padding: 7px 14px; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.88rem;
    }
    .lock-btn.locked { background: #7f1d1d; color: #fecaca; border-color: #ef4444; }
    .cube-scene {
      width: 184px; height: 184px; margin: 18px auto;
      perspective: 820px; touch-action: none; cursor: grab; user-select: none;
    }
    .cube-scene.locked { cursor: default; }
    .cube-scene:active:not(.locked) { cursor: grabbing; }
    .cube-3d {
      width: 100%; height: 100%; position: relative;
      transform-style: preserve-3d;
      transition: transform 0.14s ease-out;
    }
    .cube-3d.dragging { transition: none; }
    .cube-face-3d {
      position: absolute; width: 184px; height: 184px;
      display: grid; gap: 3px; padding: 5px;
      background: #090d16; border: 2px solid #475569; border-radius: 10px;
      backface-visibility: visible;
    }
    .sticker { border-radius: 4px; border: 1px solid rgba(0,0,0,0.45); transition: background-color 0.1s linear; }
    .move-controls { display: flex; gap: 6px; flex-wrap: wrap; justify-content: center; margin-top: 10px; direction: ltr; }
    .move-btn { background: var(--card-2); color: #f8fafc; border: 1px solid var(--border); padding: 7px 11px; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.85rem; }
    .move-btn:active { background: var(--accent); }
    .solve-btn { background: #16a34a; color: #fff; border: 1px solid #4ade80; padding: 8px 14px; border-radius: 8px; cursor: pointer; font-weight: bold; font-size: 0.88rem; }
    .play-stats { margin-top: 10px; font-size: 0.88rem; color: #38bdf8; }

    .game-box {
      margin-top: 14px; background: var(--card-2); border: 1px solid var(--border);
      border-radius: 12px; padding: 14px;
    }
    .dialpad-wrap { margin-top: 12px; background: var(--card-2); padding: 14px; border-radius: 12px; border: 1px solid var(--border); }
    .dialpad-top { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; }
    .dial-display { font-family: monospace; font-size: 1.15rem; color: #38bdf8; font-weight: bold; background: var(--bg); padding: 6px 12px; border-radius: 8px; border: 1px solid var(--border); min-width: 110px; text-align: center; direction: ltr; }
    .dialpad-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; max-width: 340px; margin: 0 auto; direction: ltr; }
    .dial-key {
      background: var(--bg); color: var(--text); border: 1px solid var(--border);
      padding: 13px; border-radius: 10px; font-size: 1.2rem; font-weight: bold; cursor: pointer;
    }
    .dial-key:active { background: var(--accent); color: #fff; }
    .dial-key.zero { grid-column: 2; }
    .dial-key.action { font-size: 0.85rem; background: #172554; color: #93c5fd; }
    .btn { width: 100%; padding: 12px; border: none; border-radius: 10px; font-size: 1rem; font-weight: bold; cursor: pointer; margin-top: 10px; }
    .btn-primary { background: var(--accent); color: #fff; }
    .btn-green { background: var(--green); color: #fff; }
    .checks { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 12px; }
    .check-item { background: var(--card-2); padding: 8px 10px; border-radius: 8px; display: flex; align-items: center; gap: 8px; font-size: 0.88rem; }
    .matrix-grid { display: grid; gap: 6px; direction: ltr; margin-top: 8px; overflow-x: auto; padding-bottom: 6px; }
    .matrix-grid input { width: 54px; padding: 7px 4px; text-align: center; font-weight: bold; font-size: 0.92rem; }
    .badge { display: inline-block; padding: 3px 8px; border-radius: 6px; font-size: 0.78rem; background: #1d4ed8; color: #dbeafe; margin-bottom: 6px; }
    .term-card { background: var(--card-2); padding: 12px; border-radius: 10px; margin-bottom: 10px; border-right: 4px solid var(--accent); }
    .term-title { font-weight: bold; color: #60a5fa; display: flex; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
    .term-cat { font-size: 0.75rem; color: var(--muted); }
    @media (max-width: 520px) { .tabs { grid-template-columns: repeat(2, 1fr); } }
  </style>
</head>
<body>
<div class="container">
  <header>
    <h1>🔐 استوديو الرموز والتشفير</h1>
    <div class="header-actions">
      <button type="button" class="icon-btn" id="lensBtn" onclick="openSearchAndKeyboard()" title="بحث">🔍</button>
      <a class="icon-btn" href="index.html">الرئيسية</a>
      <a class="icon-btn" href="subnet.html">الشبكات</a>
    </div>
  </header>

  <div id="topSearchWrap" class="search-bar-wrap">
    <input type="text" id="globalSearch" placeholder="اكتب اسم التشفير أو النوع أو الكود (Hill, Caesar, AES, PIN, OTP, CVV...)" oninput="handleGlobalSearch()" />
    <div id="quickMatches" style="margin-top:8px;"></div>
  </div>

  <div class="tabs">
    <button class="tab-btn active" onclick="openTab('gen', this)">🔑 توليد الرموز</button>
    <button class="tab-btn" onclick="openTab('rubik', this)">🧊 مكعب روبيك</button>
    <button class="tab-btn" onclick="openTab('cipher', this)">🛡️ التشفير وهيل</button>
    <button class="tab-btn" onclick="openTab('wiki', this)">📚 الموسوعة</button>
  </div>

  <div id="gen" class="panel active">
    <span class="badge">طول مفتوح حسب الإدخال (يدعم أي رقم كبير)</span>
    <div class="output-box" id="passOut">اضغط إنشاء لتوليد الرمز</div>
    <div id="strengthLabel" style="font-size:0.85rem; color:#38bdf8;">الطول المطلوب: 16 خانة</div>

    <label>نوع الرمز / المفتاح:</label>
    <select id="codeType" onchange="applyPreset()">
      <option value="password">Password (كلمة مرور شاملة)</option>
      <option value="pin">PIN (الرقم السري للهاتف / الصراف)</option>
      <option value="otp">OTP / TOTP (رمز تحقق مؤقت)</option>
      <option value="puk">PUK (رمز فك قفل الشريحة)</option>
      <option value="cvv">CVV / CVC (رمز أمان البطاقة)</option>
      <option value="recovery">Recovery Key (مفتاح استرداد مقسّم)</option>
    </select>

    <label>اكتب أي رقم للطول مباشرة (أو استخدم لوحة الأرقام بالأسفل):</label>
    <div class="row">
      <input type="number" id="lenNum" min="1" value="16" oninput="syncFromNum(this.value)" />
      <input type="range" id="lenRange" min="1" max="128" value="16" oninput="syncFromRange(this.value)" />
    </div>

    <div class="dialpad-wrap">
      <div class="dialpad-top">
        <span style="font-size:0.85rem; color:#cbd5e1;">لوحة أرقام الهاتف (لإدخال أي طول):</span>
        <div class="dial-display" id="dialBuffer">---</div>
      </div>
      <div class="dialpad-grid">
        <button type="button" class="dial-key" onclick="pressDial('1')">1</button>
        <button type="button" class="dial-key" onclick="pressDial('2')">2</button>
        <button type="button" class="dial-key" onclick="pressDial('3')">3</button>
        <button type="button" class="dial-key" onclick="pressDial('4')">4</button>
        <button type="button" class="dial-key" onclick="pressDial('5')">5</button>
        <button type="button" class="dial-key" onclick="pressDial('6')">6</button>
        <button type="button" class="dial-key" onclick="pressDial('7')">7</button>
        <button type="button" class="dial-key" onclick="pressDial('8')">8</button>
        <button type="button" class="dial-key" onclick="pressDial('9')">9</button>
        <button type="button" class="dial-key action" onclick="clearDial()">مسح</button>
        <button type="button" class="dial-key zero" onclick="pressDial('0')">0</button>
        <button type="button" class="dial-key action" onclick="applyDialAsLength()">تعيين الطول</button>
      </div>
    </div>

    <div class="checks">
      <label class="check-item"><input type="checkbox" id="up" checked /> أحرف كبيرة (A-Z)</label>
      <label class="check-item"><input type="checkbox" id="low" checked /> أحرف صغيرة (a-z)</label>
      <label class="check-item"><input type="checkbox" id="num" checked /> أرقام (0-9)</label>
      <label class="check-item"><input type="checkbox" id="sym" checked /> رموز (!@#$%)</label>
    </div>

    <button class="btn btn-primary" onclick="generateCode()">إنشاء الرمز / كلمة المرور</button>
    <button class="btn btn-green" onclick="copyText('passOut')">نسخ النتيجة</button>
  </div>

  <div id="rubik" class="panel">
    <span class="badge">Rubik's Cube 3D — 6 ألوان + أبعاد متغيرة (3×3، 5×5...) + تثبيت + لعب</span>

    <label>اختر وضع الاستخدام:</label>
    <div class="mode-switch">
      <button type="button" class="mode-btn active" id="modeCipherBtn" onclick="setRubikMode('cipher')">🔐 وضع التشفير</button>
      <button type="button" class="mode-btn" id="modePlayBtn" onclick="setRubikMode('play')">🎮 وضع اللعب</button>
    </div>

    <div id="rubikCipherControls">
      <label>النص أو الرمز المراد تشفيره بالمكعب:</label>
      <input type="text" id="rubikInput" value="FOUAD2026" />

      <label>تطبيق أبعاد سريعة (طول × عرض) على جميع الأوجه:</label>
      <div class="quick-dims">
        <button type="button" onclick="setAllFaces(3, 3)">3×3</button>
        <button type="button" onclick="setAllFaces(4, 4)">4×4</button>
        <button type="button" onclick="setAllFaces(4, 5)">4×5</button>
        <button type="button" onclick="setAllFaces(5, 5)">5×5</button>
        <button type="button" onclick="setAllFaces(6, 6)">6×6</button>
      </div>

      <label id="selectedFacesLabel">حدّد الأوجه التي تريدها من الـ 6 أوجه وأبعاد كل وجه (طول × عرض):</label>
      <div class="face-dim-list" id="facesDimContainer">
        <div class="face-dim-card" data-face="F">
          <label class="face-toggle"><input type="checkbox" class="face-en" checked onchange="renderCube3D()" /> أمام (F)</label>
          <div class="dim-pair">
            <input type="number" class="face-h" min="1" max="8" value="3" oninput="onFaceDimChange()" />
            <span class="mul-sign">×</span>
            <input type="number" class="face-w" min="1" max="8" value="3" oninput="onFaceDimChange()" />
          </div>
        </div>

        <div class="face-dim-card" data-face="B">
          <label class="face-toggle"><input type="checkbox" class="face-en" checked onchange="renderCube3D()" /> خلف (B)</label>
          <div class="dim-pair">
            <input type="number" class="face-h" min="1" max="8" value="3" oninput="onFaceDimChange()" />
            <span class="mul-sign">×</span>
            <input type="number" class="face-w" min="1" max="8" value="3" oninput="onFaceDimChange()" />
          </div>
        </div>

        <div class="face-dim-card" data-face="U">
          <label class="face-toggle"><input type="checkbox" class="face-en" checked onchange="renderCube3D()" /> فوق (U)</label>
          <div class="dim-pair">
            <input type="number" class="face-h" min="1" max="8" value="3" oninput="onFaceDimChange()" />
            <span class="mul-sign">×</span>
            <input type="number" class="face-w" min="1" max="8" value="3" oninput="onFaceDimChange()" />
          </div>
        </div>

        <div class="face-dim-card" data-face="D">
          <label class="face-toggle"><input type="checkbox" class="face-en" checked onchange="renderCube3D()" /> تحت (D)</label>
          <div class="dim-pair">
            <input type="number" class="face-h" min="1" max="8" value="3" oninput="onFaceDimChange()" />
            <span class="mul-sign">×</span>
            <input type="number" class="face-w" min="1" max="8" value="3" oninput="onFaceDimChange()" />
          </div>
        </div>

        <div class="face-dim-card" data-face="R">
          <label class="face-toggle"><input type="checkbox" class="face-en" checked onchange="renderCube3D()" /> يمين (R)</label>
          <div class="dim-pair">
            <input type="number" class="face-h" min="1" max="8" value="3" oninput="onFaceDimChange()" />
            <span class="mul-sign">×</span>
            <input type="number" class="face-w" min="1" max="8" value="3" oninput="onFaceDimChange()" />
          </div>
        </div>

        <div class="face-dim-card" data-face="L">
          <label class="face-toggle"><input type="checkbox" class="face-en" checked onchange="renderCube3D()" /> شمال (L)</label>
          <div class="dim-pair">
            <input type="number" class="face-h" min="1" max="8" value="3" oninput="onFaceDimChange()" />
            <span class="mul-sign">×</span>
            <input type="number" class="face-w" min="1" max="8" value="3" oninput="onFaceDimChange()" />
          </div>
        </div>
      </div>

      <label>عدد دورات الخلط للتشفير:</label>
      <input type="number" id="cubeMoves" min="1" value="6" />
    </div>

    <div id="rubikCipherOutputSection">
      <div class="output-box" id="rubikOut">النتيجة المشفرة بالمكعب ستظهر هنا</div>
      <div id="rubikSequence" style="font-size:0.85rem; color:#94a3b8; direction:ltr;"></div>
      <button class="btn btn-primary" onclick="runRubikCipher()">تشفير وتوليد مفتاح المكعب</button>
      <button class="btn btn-green" onclick="copyText('rubikOut')">نسخ النتيجة</button>
    </div>

    <div class="cube-stage-wrap">
      <div class="lock-bar">
        <button type="button" class="lock-btn" id="lockCubeBtn" onclick="toggleCubeLock()">🔓 المكعب حر — اضغط للتثبيت</button>
      </div>

      <div class="move-controls">
        <button type="button" class="move-btn" onclick="focusSide('F')">أمام</button>
        <button type="button" class="move-btn" onclick="focusSide('B')">خلف</button>
        <button type="button" class="move-btn" onclick="focusSide('R')">يمين</button>
        <button type="button" class="move-btn" onclick="focusSide('L')">شمال</button>
        <button type="button" class="move-btn" onclick="focusSide('U')">فوق</button>
        <button type="button" class="move-btn" onclick="focusSide('D')">تحت</button>
      </div>

      <div class="move-controls">
        <button type="button" class="move-btn" onclick="nudgeView(0, -18)">← يسار</button>
        <button type="button" class="move-btn" onclick="nudgeView(0, 18)">يمين →</button>
        <button type="button" class="move-btn" onclick="nudgeView(-18, 0)">↑ للأعلى</button>
        <button type="button" class="move-btn" onclick="nudgeView(18, 0)">↓ للأسفل</button>
      </div>

      <div class="cube-scene" id="cubeScene">
        <div class="cube-3d" id="cube3d"></div>
      </div>

      <div class="move-controls">
        <button type="button" class="move-btn" onclick="applyMove('F')">F</button>
        <button type="button" class="move-btn" onclick="applyMove('F\'')">F'</button>
        <button type="button" class="move-btn" onclick="applyMove('B')">B</button>
        <button type="button" class="move-btn" onclick="applyMove('B\'')">B'</button>
        <button type="button" class="move-btn" onclick="applyMove('U')">U</button>
        <button type="button" class="move-btn" onclick="applyMove('U\'')">U'</button>
        <button type="button" class="move-btn" onclick="applyMove('D')">D</button>
        <button type="button" class="move-btn" onclick="applyMove('D\'')">D'</button>
        <button type="button" class="move-btn" onclick="applyMove('R')">R</button>
        <button type="button" class="move-btn" onclick="applyMove('R\'')">R'</button>
        <button type="button" class="move-btn" onclick="applyMove('L')">L</button>
        <button type="button" class="move-btn" onclick="applyMove('L\'')">L'</button>
      </div>

      <div class="move-controls">
        <button type="button" class="move-btn" onclick="scrambleCube()">🔀 خلط عشوائي</button>
        <button type="button" class="solve-btn" onclick="fastSolveCube()">⚡ حل سريع</button>
        <button type="button" class="move-btn" onclick="resetCube3D()">🔄 إعادة ضبط</button>
      </div>
      <div class="play-stats" id="playStats">الحركات المنفذة: 0 | الحالة: حر 🔓</div>
    </div>
  </div>

  <div id="cipher" class="panel">
    <label>اختر أو ابحث عن خوارزمية التشفير / التجزئة:</label>
    <input type="text" id="cipherFilter" placeholder="🔍 ابحث هنا عن نوع التشفير (Hill, Caesar, Vigenere, Affine, Atbash, Rail, SHA)..." oninput="filterCipherSelect()" style="margin-bottom:8px;" />
    <select id="cipherAlgo" onchange="toggleCipherOptions()">
      <option value="hill">Hill Cipher (تشفير هيل — مصفوفة مخصصة)</option>
      <option value="caesar">Caesar Cipher (تشفير قيصر)</option>
      <option value="vigenere">Vigenère Cipher (تشفير فيجنير)</option>
      <option value="affine">Affine Cipher (تشفير أفاين)</option>
      <option value="atbash">Atbash Cipher (تشفير أتباش)</option>
      <option value="rail">Rail Fence Cipher (تشفير السياج)</option>
      <option value="sha256">SHA-256 Hashing (تجزئة رقمية)</option>
    </select>
    <label>النص المراد تشفيره:</label>
    <input type="text" id="cipherText" value="HELLO" />

    <div id="hillOptions">
      <label>أدخل الرقمين وعلامة الضرب (مثال 4 × 5 أو 5 × 5) لتشكيل المربعات:</label>
      <div class="dim-builder">
        <input type="number" id="hillRows" min="1" max="10" value="2" oninput="buildCustomMatrix()" aria-label="الرقم الأول" />
        <span class="mul-sign">×</span>
        <input type="number" id="hillCols" min="1" max="10" value="2" oninput="buildCustomMatrix()" aria-label="الرقم الثاني" />
      </div>
      <div class="quick-dims">
        <button type="button" onclick="setMatrixDims(2, 2)">2×2 (4)</button>
        <button type="button" onclick="setMatrixDims(3, 3)">3×3 (9)</button>
        <button type="button" onclick="setMatrixDims(4, 5)">4×5 (20)</button>
        <button type="button" onclick="setMatrixDims(5, 5)">5×5 (25)</button>
      </div>
      <div id="hillMatrixInfo" style="font-size:0.84rem; color:#94a3b8; margin-top:8px;">المصفوفة: 2×2 = 4 مربعات (mod 26)</div>
      <div class="matrix-grid" id="hillMatrixGrid"></div>
    </div>

    <div id="keyOptions" style="display:none;"><label id="keyLabel">المفتاح:</label><input type="text" id="cipherKey" value="3" /></div>

    <label>الإجابة الأخيرة (الناتج النهائي):</label>
    <div class="output-box" id="cipherOut">الناتج المشفر سيظهر هنا</div>

    <button class="btn btn-primary" onclick="runCipher()">تنفيذ التشفير الآن</button>
    <button class="btn btn-green" onclick="copyText('cipherOut')">نسخ الإجابة الأخيرة</button>

    <label>الحل الكامل (شرح الملزمة خطوة بخطوة):</label>
    <div class="steps-box" id="cipherSteps">اضغط "تنفيذ التشفير الآن" لعرض الحل الكامل مكتوباً بوضوح.</div>

    <div class="game-box">
      <div style="font-weight:bold; color:#38bdf8; margin-bottom:6px;">🎮 لعبة تحدي فك التشفير (قيصر)</div>
      <div id="cipherChallengeText" style="font-family:monospace; font-size:1.05rem; color:#f8fafc; margin-bottom:8px;">النص المشفر: KHOOR | الإزاحة: 3</div>
      <div class="row">
        <input type="text" id="cipherGuessInput" placeholder="اكتب النص الأصلي لفك الشفرة..." />
        <button type="button" class="icon-btn" onclick="checkCipherGuess()">تحقق</button>
        <button type="button" class="icon-btn" onclick="newCipherChallenge()">تحدي جديد</button>
      </div>
      <div id="cipherGameResult" style="margin-top:8px; font-size:0.9rem; color:#34d399;"></div>
    </div>
  </div>

  <div id="wiki" class="panel">
    <label>🔍 بحث في موسوعة الرموز والتشفير وأمن البنوك:</label>
    <input type="text" id="wikiSearch" placeholder="ابحث عن PIN, PUK, OTP, Hill, AES, RSA, ECC, CVV, EMV, 2FA, SHA-256..." oninput="renderWiki()" />
    <div id="wikiList" style="margin-top:12px; max-height:420px; overflow-y:auto;"></div>
  </div>
</div>
<script>
  let dialDigits = '';
  let rotX = -22, rotY = 28;
  let isCubeLocked = false;
  let manualMoves = [];
  let rubikMode = 'cipher';
  let solveTimer = null;

  const challenges = [
    { cipher: 'KHOOR', shift: 3, plain: 'HELLO' },
    { cipher: 'IRXDG', shift: 3, plain: 'FOUAD' },
    { cipher: 'VHFUHW', shift: 3, plain: 'SECRET' },
    { cipher: 'FBER', shift: 13, plain: 'SORE' }
  ];
  let currentChallenge = challenges[0];

  const faceColors = {
    U: '#f8fafc', // أبيض
    D: '#eab308', // أصفر
    R: '#ef4444', // أحمر
    L: '#f97316', // برتقالي
    F: '#22c55e', // أخضر
    B: '#3b82f6'  // أزرق
  };

  let cubeState = {};

  function initCubeState() {
    ['F', 'B', 'U', 'D', 'R', 'L'].forEach(f => {
      cubeState[f] = Array(64).fill(faceColors[f]);
    });
  }

  function clampPitch(deg) {
    return Math.max(-75, Math.min(75, deg));
  }

  function applyCubeTransform(dragging = false) {
    const cubeEl = document.getElementById('cube3d');
    if (!cubeEl) return;
    cubeEl.classList.toggle('dragging', dragging);
    cubeEl.style.transform = `rotateX(${rotX}deg) rotateY(${rotY}deg)`;
  }

  function updateLockUI() {
    const btn = document.getElementById('lockCubeBtn');
    const scene = document.getElementById('cubeScene');
    if (btn) {
      btn.classList.toggle('locked', isCubeLocked);
      btn.textContent = isCubeLocked ? '🔒 المكعب مثبت — اضغط لفك التثبيت' : '🔓 المكعب حر — اضغط للتثبيت';
    }
    if (scene) scene.classList.toggle('locked', isCubeLocked);
    document.getElementById('playStats').textContent =
      `الحركات المنفذة: ${manualMoves.length} | الحالة: ${isCubeLocked ? 'مثبت 🔒' : 'حر 🔓'}`;
  }

  function toggleCubeLock() {
    isCubeLocked = !isCubeLocked;
    updateLockUI();
  }

  function focusSide(side) {
    const angles = {
      F: [0, 0],
      B: [0, 180],
      R: [0, -90],
      L: [0, 90],
      U: [-75, 0],
      D: [75, 0]
    };
    const pair = angles[side] || [-22, 28];
    rotX = clampPitch(pair[0]);
    rotY = pair[1];
    isCubeLocked = true;
    applyCubeTransform(false);
    updateLockUI();
  }

  function nudgeView(dX, dY) {
    if (isCubeLocked) {
      isCubeLocked = false;
      updateLockUI();
    }
    rotX = clampPitch(rotX + dX);
    rotY += dY;
    applyCubeTransform(false);
  }

  function newCipherChallenge() {
    const idx = Math.floor(Math.random() * challenges.length);
    currentChallenge = challenges[idx];
    document.getElementById('cipherChallengeText').textContent =
      `النص المشفر: ${currentChallenge.cipher} | الإزاحة: ${currentChallenge.shift}`;
    document.getElementById('cipherGuessInput').value = '';
    document.getElementById('cipherGameResult').textContent = '';
  }

  function checkCipherGuess() {
    const guess = document.getElementById('cipherGuessInput').value.trim().toUpperCase();
    const resEl = document.getElementById('cipherGameResult');
    if (!guess) {
      resEl.textContent = 'اكتب محاولتك أولاً.';
      return;
    }
    if (guess === currentChallenge.plain) {
      resEl.textContent = `أحسنت! الإجابة الصحيحة هي ${currentChallenge.plain}.`;
    } else {
      resEl.textContent = `ليست صحيحة بعد، جرّب إزاحة كل حرف للخلف بمقدار ${currentChallenge.shift}.`;
    }
  }

  function setRubikMode(mode) {
    rubikMode = mode;
    const isPlay = mode === 'play';
    document.getElementById('modeCipherBtn').classList.toggle('active', !isPlay);
    document.getElementById('modePlayBtn').classList.toggle('active', isPlay);
    document.getElementById('rubikCipherControls').style.display = isPlay ? 'none' : 'block';
    document.getElementById('rubikCipherOutputSection').style.display = isPlay ? 'none' : 'block';
    if (isPlay) {
      setAllFaces(3, 3);
      resetCube3D();
    } else {
      renderCube3D();
    }
  }

  function onFaceDimChange() {
    renderCube3D();
    if (rubikMode === 'cipher') runRubikCipher();
  }

  function renderCube3D() {
    const cubeEl = document.getElementById('cube3d');
    if (!cubeEl) return;
    const transforms = {
      F: 'translateZ(92px)',
      B: 'rotateY(180deg) translateZ(92px)',
      R: 'rotateY(90deg) translateZ(92px)',
      L: 'rotateY(-90deg) translateZ(92px)',
      U: 'rotateX(90deg) translateZ(92px)',
      D: 'rotateX(-90deg) translateZ(92px)'
    };

    const cards = Array.from(document.querySelectorAll('.face-dim-card'));
    let activeCount = 0;
    let html = '';

    cards.forEach(card => {
      const f = card.getAttribute('data-face');
      const enabled = card.querySelector('.face-en').checked;
      if (enabled) activeCount++;
      const hInp = card.querySelector('.face-h');
      const wInp = card.querySelector('.face-w');
      const r = Math.max(1, Math.min(8, parseInt(hInp.value, 10) || 1));
      const c = Math.max(1, Math.min(8, parseInt(wInp.value, 10) || 1));
      const total = r * c;
      const baseColor = enabled ? faceColors[f] : '#1e293b';

      let stickers = '';
      for (let i = 0; i < total; i++) {
        const col = enabled ? (cubeState[f][i] || baseColor) : '#1e293b';
        stickers += `<div class="sticker" style="background:${col};"></div>`;
      }
      html += `<div class="cube-face-3d" style="transform:${transforms[f]}; grid-template-columns:repeat(${c},minmax(0,1fr)); grid-template-rows:repeat(${r},minmax(0,1fr)); opacity:${enabled ? '1' : '0.25'};">${stickers}</div>`;
    });

    cubeEl.innerHTML = html;
    applyCubeTransform(false);
    document.getElementById('selectedFacesLabel').textContent =
      `الأوجه المختارة (${activeCount} من 6) — حدّد الأوجه وأبعاد كل وجه (طول × عرض):`;
    updateLockUI();
  }

  function applyMove(moveCode, record = true) {
    if (record) manualMoves.push(moveCode);
    const face = moveCode[0];
    const isPrime = moveCode.endsWith("'");
    const palette = Object.values(faceColors);
    const arr = cubeState[face] || [];
    const step = isPrime ? -1 : 1;

    for (let i = 0; i < arr.length; i++) {
      const curIdx = palette.indexOf(arr[i]);
      const nextIdx = ((curIdx + step) % palette.length + palette.length) % palette.length;
      arr[i] = palette[nextIdx];
    }

    if (!isCubeLocked) {
      if (face === 'U') rotX = clampPitch(rotX - (isPrime ? -10 : 10));
      else if (face === 'D') rotX = clampPitch(rotX + (isPrime ? -10 : 10));
      else if (face === 'R') rotY += isPrime ? -12 : 12;
      else if (face === 'L') rotY -= isPrime ? -12 : 12;
      else rotY += isPrime ? -10 : 10;
    }

    renderCube3D();
    if (rubikMode === 'cipher') runRubikCipher();
  }

  function scrambleCube() {
    if (solveTimer) clearInterval(solveTimer);
    const moves = ["F", "F'", "B", "B'", "U", "U'", "D", "D'", "R", "R'", "L", "L'"];
    for (let i = 0; i < 8; i++) {
      const m = moves[Math.floor(Math.random() * moves.length)];
      applyMove(m, true);
    }
  }

  function fastSolveCube() {
    if (solveTimer) clearInterval(solveTimer);
    if (!manualMoves.length) {
      resetCube3D();
      document.getElementById('playStats').textContent = 'المكعب محلول مسبقاً ⚡';
      return;
    }
    const reverseStack = [...manualMoves].reverse().map(m => m.endsWith("'") ? m[0] : m + "'");
    manualMoves = [];
    let idx = 0;
    solveTimer = setInterval(() => {
      if (idx >= reverseStack.length) {
        clearInterval(solveTimer);
        initCubeState();
        rotX = -22;
        rotY = 28;
        renderCube3D();
        document.getElementById('playStats').textContent = 'تم الحل السريع بنجاح ⚡';
        return;
      }
      applyMove(reverseStack[idx++], false);
    }, 65);
  }

  function resetCube3D() {
    if (solveTimer) clearInterval(solveTimer);
    rotX = -22;
    rotY = 28;
    isCubeLocked = false;
    manualMoves = [];
    initCubeState();
    renderCube3D();
  }

  function setupCubeDrag() {
    const scene = document.getElementById('cubeScene');
    if (!scene) return;
    let dragging = false, lastX = 0, lastY = 0;

    function getPt(e) {
      if (e.touches && e.touches.length) return { x: e.touches[0].clientX, y: e.touches[0].clientY };
      return { x: e.clientX, y: e.clientY };
    }

    function onStart(e) {
      if (isCubeLocked) return;
      const pt = getPt(e);
      if (pt.x === undefined || pt.y === undefined) return;
      dragging = true;
      lastX = pt.x;
      lastY = pt.y;
      applyCubeTransform(true);
    }

    function onMove(e) {
      if (!dragging || isCubeLocked) return;
      if (e.cancelable) e.preventDefault();
      const pt = getPt(e);
      if (pt.x === undefined || pt.y === undefined) return;
      const dx = pt.x - lastX;
      const dy = pt.y - lastY;
      lastX = pt.x;
      lastY = pt.y;
      rotY += dx * 0.55;
      rotX = clampPitch(rotX - dy * 0.55);
      applyCubeTransform(true);
    }

    function onEnd() {
      if (!dragging) return;
      dragging = false;
      applyCubeTransform(false);
    }

    scene.addEventListener('pointerdown', onStart);
    window.addEventListener('pointermove', onMove, { passive: false });
    window.addEventListener('pointerup', onEnd);
    window.addEventListener('pointercancel', onEnd);

    scene.addEventListener('touchstart', onStart, { passive: true });
    scene.addEventListener('touchmove', onMove, { passive: false });
    scene.addEventListener('touchend', onEnd);
    scene.addEventListener('touchcancel', onEnd);
  }

  const allCipherOptions = [
    { val: 'hill', label: 'Hill Cipher (تشفير هيل — مصفوفة مخصصة)' },
    { val: 'caesar', label: 'Caesar Cipher (تشفير قيصر)' },
    { val: 'vigenere', label: 'Vigenère Cipher (تشفير فيجنير)' },
    { val: 'affine', label: 'Affine Cipher (تشفير أفاين)' },
    { val: 'atbash', label: 'Atbash Cipher (تشفير أتباش)' },
    { val: 'rail', label: 'Rail Fence Cipher (تشفير السياج)' },
    { val: 'sha256', label: 'SHA-256 Hashing (تجزئة رقمية)' }
  ];

  const defaultHill2 = [[3, 3], [2, 5]];

  function setMatrixDims(r, c) {
    document.getElementById('hillRows').value = r;
    document.getElementById('hillCols').value = c;
    buildCustomMatrix();
  }

  function buildCustomMatrix() {
    const rawR = parseInt(document.getElementById('hillRows').value, 10);
    const rawC = parseInt(document.getElementById('hillCols').value, 10);
    const rows = Math.max(1, Math.min(10, isNaN(rawR) ? 2 : rawR));
    const cols = Math.max(1, Math.min(10, isNaN(rawC) ? 2 : rawC));
    const grid = document.getElementById('hillMatrixGrid');
    const oldVals = Array.from(grid.querySelectorAll('input')).map(el => el.value);
    grid.style.gridTemplateColumns = `repeat(${cols}, 54px)`;

    let html = '';
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const flatIdx = r * cols + c;
        let defVal = (r === c) ? 1 : 0;
        if (rows === 2 && cols === 2) defVal = defaultHill2[r][c];
        const val = oldVals[flatIdx] !== undefined && oldVals[flatIdx] !== '' ? oldVals[flatIdx] : defVal;
        html += `<input type="number" class="hill-cell" data-r="${r}" data-c="${c}" value="${val}" />`;
      }
    }
    grid.innerHTML = html;
    document.getElementById('hillMatrixInfo').textContent = `المصفوفة: ${rows}×${cols} = ${rows * cols} مربعاً (mod 26)`;
  }

  function getCustomMatrix(rows, cols) {
    const mat = Array.from({ length: rows }, () => Array(cols).fill(0));
    document.querySelectorAll('.hill-cell').forEach(inp => {
      const r = parseInt(inp.getAttribute('data-r'), 10);
      const c = parseInt(inp.getAttribute('data-c'), 10);
      if (r < rows && c < cols) mat[r][c] = parseInt(inp.value, 10) || 0;
    });
    return mat;
  }

  function openTab(id, btn) {
    document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.getElementById(id).classList.add('active');
    if (btn) btn.classList.add('active');
    else {
      const idx = ['gen', 'rubik', 'cipher', 'wiki'].indexOf(id);
      const btns = document.querySelectorAll('.tab-btn');
      if (btns[idx]) btns[idx].classList.add('active');
    }
    if (id === 'rubik') renderCube3D();
  }

  function openSearchAndKeyboard() {
    const wrap = document.getElementById('topSearchWrap');
    wrap.classList.add('open');
    const inp = document.getElementById('globalSearch');
    inp.focus();
    inp.click();
  }

  function selectCipherFromSearch(val) {
    openTab('cipher');
    const sel = document.getElementById('cipherAlgo');
    sel.innerHTML = allCipherOptions.map(c => `<option value="${c.val}">${c.label}</option>`).join('');
    sel.value = val;
    toggleCipherOptions();
    document.getElementById('topSearchWrap').classList.remove('open');
  }

  function handleGlobalSearch() {
    const q = document.getElementById('globalSearch').value.trim().toLowerCase();
    const box = document.getElementById('quickMatches');
    if (!q) { box.innerHTML = ''; return; }
    const cipherHits = allCipherOptions.filter(c => c.label.toLowerCase().includes(q) || c.val.includes(q));
    const termHits = terms.filter(t => t.en.toLowerCase().includes(q) || t.ar.includes(q) || t.desc.includes(q) || t.cat.includes(q)).slice(0, 6);
    let html = '';
    if (cipherHits.length) {
      html += '<div style="font-size:0.8rem;color:#60a5fa;margin-bottom:4px;">خوارزميات التشفير:</div>' +
        cipherHits.map(c => `<button type="button" class="icon-btn" style="margin:2px;" onclick="selectCipherFromSearch('${c.val}')">${c.label}</button>`).join('');
    }
    if (termHits.length) {
      html += '<div style="font-size:0.8rem;color:#34d399;margin-top:6px;">الرموز والمصطلحات:</div>' +
        termHits.map(t => `<div style="font-size:0.82rem;color:#e2e8f0;padding:3px 0;">• <b>${t.en}</b> (${t.ar}): ${t.desc}</div>`).join('');
    }
    box.innerHTML = html || '<div style="font-size:0.82rem;color:#94a3b8;">لا توجد نتائج مطابقة</div>';
  }

  function filterCipherSelect() {
    const q = document.getElementById('cipherFilter').value.trim().toLowerCase();
    const sel = document.getElementById('cipherAlgo');
    const matches = allCipherOptions.filter(c => c.label.toLowerCase().includes(q) || c.val.includes(q));
    sel.innerHTML = (matches.length ? matches : allCipherOptions).map(c => `<option value="${c.val}">${c.label}</option>`).join('');
    toggleCipherOptions();
  }

  function pressDial(d) {
    dialDigits += d;
    document.getElementById('dialBuffer').textContent = dialDigits;
  }

  function clearDial() {
    dialDigits = '';
    document.getElementById('dialBuffer').textContent = '---';
  }

  function applyDialAsLength() {
    if (!dialDigits) return;
    const n = parseInt(dialDigits, 10);
    if (!isNaN(n) && n >= 1) {
      syncFromNum(n);
      generateCode();
    }
    clearDial();
  }

  function syncFromNum(val) {
    let n = parseInt(val, 10);
    if (isNaN(n) || n < 1) n = 1;
    document.getElementById('lenNum').value = n;
    document.getElementById('lenRange').value = Math.min(n, 128);
  }

  function syncFromRange(val) {
    let n = parseInt(val, 10);
    if (isNaN(n) || n < 1) n = 1;
    document.getElementById('lenNum').value = n;
    document.getElementById('lenRange').value = Math.min(n, 128);
  }

  function applyPreset() {
    const t = document.getElementById('codeType').value;
    const up = document.getElementById('up'), low = document.getElementById('low'), num = document.getElementById('num'), sym = document.getElementById('sym');
    if (t === 'pin') { syncFromNum(4); up.checked = low.checked = sym.checked = false; num.checked = true; }
    else if (t === 'otp') { syncFromNum(6); up.checked = low.checked = sym.checked = false; num.checked = true; }
    else if (t === 'puk') { syncFromNum(8); up.checked = low.checked = sym.checked = false; num.checked = true; }
    else if (t === 'cvv') { syncFromNum(3); up.checked = low.checked = sym.checked = false; num.checked = true; }
    else if (t === 'recovery') { syncFromNum(16); up.checked = num.checked = true; low.checked = sym.checked = false; }
    else { syncFromNum(16); up.checked = low.checked = num.checked = sym.checked = true; }
  }

  function generateCode() {
    const rawLen = parseInt(document.getElementById('lenNum').value, 10);
    const len = isNaN(rawLen) || rawLen < 1 ? 1 : rawLen;
    const type = document.getElementById('codeType').value;
    let chars = '';
    if (document.getElementById('up').checked) chars += 'ABCDEFGHIJKLMNOPQRSTUVWXYZ';
    if (document.getElementById('low').checked) chars += 'abcdefghijklmnopqrstuvwxyz';
    if (document.getElementById('num').checked) chars += '0123456789';
    if (document.getElementById('sym').checked) chars += '!@#$%^&*()_+-={}[]<>?';
    if (!chars) return;

    const maxSafeDisplay = 20000;
    const actualGen = Math.min(len, maxSafeDisplay);
    let res = '';
    const chunkSize = 4096;
    for (let offset = 0; offset < actualGen; offset += chunkSize) {
      const part = Math.min(chunkSize, actualGen - offset);
      const arr = new Uint32Array(part);
      crypto.getRandomValues(arr);
      for (let i = 0; i < part; i++) res += chars[arr[i] % chars.length];
    }
    if (type === 'recovery' && res.length >= 4) res = res.match(/.{1,4}/g).join('-');
    const note = len > maxSafeDisplay ? ` (تم عرض أول ${maxSafeDisplay} خانة من أصل ${len} لحماية المتصفح)` : '';
    document.getElementById('passOut').textContent = res;
    document.getElementById('strengthLabel').textContent = 'الطول المطلوب: ' + len + ' خانة' + note;
  }

  function setAllFaces(h, w) {
    document.querySelectorAll('.face-dim-card').forEach(card => {
      card.querySelector('.face-h').value = h;
      card.querySelector('.face-w').value = w;
    });
    renderCube3D();
    if (rubikMode === 'cipher') runRubikCipher();
  }

  function getActiveFacesConfig() {
    const list = [];
    document.querySelectorAll('.face-dim-card').forEach(card => {
      const enabled = card.querySelector('.face-en').checked;
      if (!enabled) return;
      const face = card.getAttribute('data-face');
      const h = Math.max(1, parseInt(card.querySelector('.face-h').value, 10) || 1);
      const w = Math.max(1, parseInt(card.querySelector('.face-w').value, 10) || 1);
      list.push({ face, h, w, area: h * w });
    });
    return list;
  }

  function runRubikCipher() {
    const input = document.getElementById('rubikInput').value.trim() || 'FOUAD';
    const activeFaces = getActiveFacesConfig();
    if (!activeFaces.length) return;
    const movesCount = Math.max(1, parseInt(document.getElementById('cubeMoves').value, 10) || 6);
    const modifiers = ['', "'", '2'];
    let seq = [], shiftSum = 0;
    const shownMoves = Math.min(movesCount, 64);

    for (let i = 0; i < shownMoves; i++) {
      const cfg = activeFaces[(i + input.charCodeAt(i % input.length)) % activeFaces.length];
      const mod = modifiers[(i + cfg.h + cfg.w) % modifiers.length];
      seq.push(cfg.face + mod);
      shiftSum += cfg.face.charCodeAt(0) * (i + 1) + cfg.area;
    }

    manualMoves.forEach((m, idx) => {
      shiftSum += m.charCodeAt(0) * (idx + 3);
    });

    const totalArea = activeFaces.reduce((acc, f) => acc + f.area, 0);
    const alphabet = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%&*';
    let encrypted = '';
    for (let i = 0; i < input.length; i++) {
      const idx = alphabet.indexOf(input[i].toUpperCase());
      encrypted += idx !== -1 ? alphabet[(idx + shiftSum + i * totalArea) % alphabet.length] : input[i];
    }

    const summary = activeFaces.map(f => `${f.face}:${f.h}×${f.w}`).join(' | ');
    document.getElementById('rubikOut').textContent = encrypted;
    document.getElementById('rubikSequence').textContent = `${summary} | Moves(${movesCount}): ${seq.join(' ')}`;
  }

  function toggleCipherOptions() {
    const algo = document.getElementById('cipherAlgo').value;
    document.getElementById('hillOptions').style.display = algo === 'hill' ? 'block' : 'none';
    const keyOpt = document.getElementById('keyOptions');
    const keyLbl = document.getElementById('keyLabel');
    if (['caesar', 'vigenere', 'affine', 'rail'].includes(algo)) {
      keyOpt.style.display = 'block';
      if (algo === 'caesar') keyLbl.textContent = 'مقدار الإزاحة (رقم):';
      if (algo === 'vigenere') keyLbl.textContent = 'كلمة المفتاح (أحرف إنجليزية):';
      if (algo === 'affine') keyLbl.textContent = 'معاملات a,b (مثال: 5,8):';
      if (algo === 'rail') keyLbl.textContent = 'عدد الصفوف (Rails):';
    } else {
      keyOpt.style.display = 'none';
    }
  }

  function mod26(n) {
    return ((n % 26) + 26) % 26;
  }

  async function runCipher() {
    const algo = document.getElementById('cipherAlgo').value;
    const raw = document.getElementById('cipherText').value;
    const clean = raw.toUpperCase().replace(/[^A-Z]/g, '');
    let out = '';
    let steps = [];

    if (algo === 'hill') {
      const rawR = parseInt(document.getElementById('hillRows').value, 10);
      const rawC = parseInt(document.getElementById('hillCols').value, 10);
      const rows = Math.max(1, Math.min(10, isNaN(rawR) ? 2 : rawR));
      const cols = Math.max(1, Math.min(10, isNaN(rawC) ? 2 : rawC));
      const mat = getCustomMatrix(rows, cols);

      if (!clean) {
        out = 'أدخل نصاً صالحاً';
        steps.push('تنبيه: لم يتم العثور على أحرف إنجليزية (A-Z) في النص المدخل.');
      } else {
        const rem = clean.length % cols;
        const padded = rem === 0 ? clean : clean + 'X'.repeat(cols - rem);
        steps.push(`=== تشفير هيل (Hill Cipher) — مصفوفة ${rows}×${cols} (mod 26) ===`);
        steps.push(`القاعدة: A=0, B=1, ..., Z=25 | C = (K * P) mod 26`);
        steps.push(`مصفوفة المفتاح K (${rows}×${cols}):`);
        mat.forEach((rArr, idx) => steps.push(`  الصف ${idx + 1}: [ ${rArr.join(' , ')} ]`));
        steps.push(`النص بعد التنظيف: ${clean}`);
        steps.push(`النص المقسّم إلى متجهات بطول ${cols}: ${padded}`);
        steps.push('--- خطوات الحساب ---');

        let blockNum = 1;
        for (let i = 0; i < padded.length; i += cols) {
          const vec = [];
          const blockChars = [];
          for (let k = 0; k < cols; k++) {
            const ch = padded[i + k];
            blockChars.push(ch);
            vec.push(ch.charCodeAt(0) - 65);
          }
          steps.push(`المجموعة (${blockNum++}): الحروف [${blockChars.join(' , ')}] -> القيم [${vec.join(' , ')}]`);
          let blockCipher = '';
          for (let r = 0; r < rows; r++) {
            let sum = 0;
            const termsArr = [];
            for (let c = 0; c < cols; c++) {
              sum += mat[r][c] * vec[c];
              termsArr.push(`(${mat[r][c]} × ${vec[c]})`);
            }
            const mVal = mod26(sum);
            const encCh = String.fromCharCode(mVal + 65);
            blockCipher += encCh;
            steps.push(`  الخانة ${r + 1}: ${termsArr.join(' + ')} = ${sum}  -->  ${sum} mod 26 = ${mVal}  -->  الحرف: ${encCh}`);
          }
          out += blockCipher;
          steps.push(`  ناتج المجموعة: ${blockCipher}`);
        }
        steps.push(`=== الإجابة الأخيرة: ${out} ===`);
      }
    } else if (algo === 'caesar') {
      const sRaw = parseInt(document.getElementById('cipherKey').value, 10);
      const s = mod26(isNaN(sRaw) ? 3 : sRaw);
      steps.push(`=== تشفير قيصر (Caesar Cipher) ===`);
      steps.push(`القاعدة: E(x) = (x + k) mod 26 | حيث k = ${s}`);
      steps.push(`النص المدخل (A-Z): ${clean || '(فارغ)'}`);
      steps.push('--- خطوات الحل ---');
      for (const ch of clean) {
        const x = ch.charCodeAt(0) - 65;
        const e = mod26(x + s);
        const encCh = String.fromCharCode(e + 65);
        out += encCh;
        steps.push(`الحرف ${ch} (رقمه ${x}): (${x} + ${s}) mod 26 = ${x + s} mod 26 = ${e} --> الحرف: ${encCh}`);
      }
      if (!out) out = 'أدخل نصاً صالحاً';
      steps.push(`=== الإجابة الأخيرة: ${out} ===`);
    } else if (algo === 'vigenere') {
      const k = document.getElementById('cipherKey').value.toUpperCase().replace(/[^A-Z]/g, '') || 'KEY';
      steps.push(`=== تشفير فيجنير (Vigenère Cipher) ===`);
      steps.push(`القاعدة: E_i = (P_i + K_i) mod 26 | المفتاح: ${k}`);
      steps.push(`النص المدخل (A-Z): ${clean || '(فارغ)'}`);
      steps.push('--- خطوات الحل ---');
      for (let i = 0; i < clean.length; i++) {
        const pCh = clean[i];
        const kCh = k[i % k.length];
        const p = pCh.charCodeAt(0) - 65;
        const kv = kCh.charCodeAt(0) - 65;
        const e = mod26(p + kv);
        const encCh = String.fromCharCode(e + 65);
        out += encCh;
        steps.push(`الخطوة ${i + 1}: النص ${pCh}(${p}) + المفتاح ${kCh}(${kv}) = ${p + kv} mod 26 = ${e} --> الحرف: ${encCh}`);
      }
      if (!out) out = 'أدخل نصاً صالحاً';
      steps.push(`=== الإجابة الأخيرة: ${out} ===`);
    } else if (algo === 'affine') {
      const pParts = document.getElementById('cipherKey').value.split(',');
      const aParsed = parseInt(pParts[0], 10);
      const bParsed = parseInt(pParts[1], 10);
      const aVal = isNaN(aParsed) ? 5 : aParsed;
      const bVal = isNaN(bParsed) ? 8 : bParsed;
      steps.push(`=== تشفير أفاين (Affine Cipher) ===`);
      steps.push(`القاعدة: E(x) = (${aVal} × x + ${bVal}) mod 26`);
      steps.push(`النص المدخل (A-Z): ${clean || '(فارغ)'}`);
      steps.push('--- خطوات الحل ---');
      for (const ch of clean) {
        const x = ch.charCodeAt(0) - 65;
        const rawCalc = aVal * x + bVal;
        const e = mod26(rawCalc);
        const encCh = String.fromCharCode(e + 65);
        out += encCh;
        steps.push(`الحرف ${ch} (x = ${x}): (${aVal} × ${x} + ${bVal}) = ${rawCalc} --> ${rawCalc} mod 26 = ${e} --> الحرف: ${encCh}`);
      }
      if (!out) out = 'أدخل نصاً صالحاً';
      steps.push(`=== الإجابة الأخيرة: ${out} ===`);
    } else if (algo === 'atbash') {
      steps.push(`=== تشفير أتباش (Atbash Cipher) ===`);
      steps.push(`القاعدة: E(x) = (25 - x) mod 26 | عكس الترتيب الأبجدي`);
      steps.push(`النص المدخل (A-Z): ${clean || '(فارغ)'}`);
      steps.push('--- خطوات الحل ---');
      for (const ch of clean) {
        const x = ch.charCodeAt(0) - 65;
        const e = 25 - x;
        const encCh = String.fromCharCode(e + 65);
        out += encCh;
        steps.push(`الحرف ${ch} (رقمه ${x}): 25 - ${x} = ${e} --> الحرف: ${encCh}`);
      }
      if (!out) out = 'أدخل نصاً صالحاً';
      steps.push(`=== الإجابة الأخيرة: ${out} ===`);
    } else if (algo === 'rail') {
      const rails = Math.max(2, parseInt(document.getElementById('cipherKey').value, 10) || 3);
      const rows = Array.from({ length: rails }, () => '');
      const rowLogs = Array.from({ length: rails }, () => []);
      let r = 0, dir = 1;
      for (const ch of clean) {
        rows[r] += ch;
        rowLogs[r].push(ch);
        if (r === 0) dir = 1;
        else if (r === rails - 1) dir = -1;
        r += dir;
      }
      out = rows.join('');
      steps.push(`=== تشفير السياج (Rail Fence Cipher) ===`);
      steps.push(`عدد الصفوف (Rails): ${rails} | النص: ${clean || '(فارغ)'}`);
      steps.push('--- توزيع الحروف على الصفوف ---');
      rowLogs.forEach((arr, idx) => steps.push(`الصف ${idx + 1}: ${arr.join(' ') || '(فارغ)'}`));
      steps.push(`قراءة الصفوف متتابعة --> الإجابة الأخيرة: ${out || '(فارغ)'}`);
      if (!out) out = 'أدخل نصاً صالحاً';
    } else if (algo === 'sha256') {
      const buf = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(raw));
      out = Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, '0')).join('');
      steps.push(`=== التجزئة الرقمية (SHA-256) ===`);
      steps.push(`النص الأصلي: "${raw}"`);
      steps.push(`تحويل النص إلى بايتات UTF-8 وتوسيعه إلى كتل 512-bit ثم تنفيذ 64 دورة ضغط`);
      steps.push(`الناتج الست عشري (64 خانة): ${out}`);
      steps.push(`=== الإجابة الأخيرة: ${out} ===`);
    }

    document.getElementById('cipherOut').textContent = out;
    document.getElementById('cipherSteps').textContent = steps.join('\n');
  }

  const terms = [
    { en: 'PIN', ar: 'الرقم السري الشخصي', cat: 'رموز الهواتف والكمبيوتر', desc: 'رمز رقمي قصير لحماية الهاتف أو البطاقة.' },
    { en: 'PUK', ar: 'رمز فك قفل الشريحة', cat: 'رموز الهواتف والكمبيوتر', desc: 'رمز لإلغاء قفل شريحة SIM بعد إدخال PIN خاطئ.' },
    { en: 'OTP / TOTP', ar: 'رمز التحقق لمرة واحدة', cat: 'رموز الهواتف والكمبيوتر', desc: 'رمز مؤقت لمرة واحدة أو لفترة زمنية محددة.' },
    { en: 'TAC', ar: 'رمز مصادقة المعاملة', cat: 'رموز الهواتف والبنوك', desc: 'رمز تحقق يُرسل لتأكيد معاملة مالية محددة.' },
    { en: 'Recovery Code', ar: 'رمز استعادة الحساب', cat: 'رموز الهواتف والكمبيوتر', desc: 'رموز احتياطية لاستعادة الدخول عند فقدان وسيلة التحقق.' },
    { en: 'CAPTCHA', ar: 'اختبار التحقق من المستخدم', cat: 'رموز الويب والحماية', desc: 'اختبار للتمييز بين الإنسان والبرمجيات الآلية.' },
    { en: 'Hill Cipher', ar: 'تشفير هيل', cat: 'خوارزميات التشفير', desc: 'تشفير يعتمد على ضرب المصفوفات mod 26.' },
    { en: 'Caesar Cipher', ar: 'تشفير قيصر', cat: 'خوارزميات التشفير', desc: 'تشفير بالإزاحة الثابتة على الحروف.' },
    { en: 'Vigenère Cipher', ar: 'تشفير فيجنير', cat: 'خوارزميات التشفير', desc: 'تشفير متعدد الأبجديات بمفتاح نصي.' },
    { en: 'Playfair Cipher', ar: 'تشفير بلايفير', cat: 'خوارزميات التشفير', desc: 'تشفير ثنائي الحروف عبر مصفوفة 5×5.' },
    { en: 'Affine Cipher', ar: 'تشفير أفاين', cat: 'خوارزميات التشفير', desc: 'تشفير استبدال رياضي خطي mod 26.' },
    { en: 'Atbash Cipher', ar: 'تشفير أتباش', cat: 'خوارزميات التشفير', desc: 'عكس ترتيب الحروف الأبجدية.' },
    { en: 'Rail Fence Cipher', ar: 'تشفير السياج', cat: 'خوارزميات التشفير', desc: 'تشفير تبديل بترتيب الحروف في مسارات متموجة.' },
    { en: 'RSA & ECC', ar: 'التشفير غير المتماثل والمنحنيات الإهليلجية', cat: 'خوارزميات التشفير', desc: 'مفتاح عام ومفتاح خاص لتأمين الاتصال والتوقيع.' },
    { en: 'AES & 3DES', ar: 'معيار التشفير المتقدم والثلاثي', cat: 'خوارزميات التشفير', desc: 'خوارزميات تشفير متماثلة لحماية البيانات والبنوك.' },
    { en: 'CVV / CVC', ar: 'رمز أمان البطاقة', cat: 'أمن البنوك', desc: 'رمز تحقق إضافي لبطاقات الدفع.' },
    { en: 'EMV & 3D Secure', ar: 'معيار الشرائح والدفع الآمن', cat: 'أمن البنوك', desc: 'حماية شرائح البطاقات والمعاملات عبر الإنترنت.' },
    { en: 'Tokenization', ar: 'الترميز البنكي', cat: 'أمن البنوك', desc: 'استبدال رقم البطاقة الحقيقي برمز بديل آمن.' },
    { en: '2FA / MFA', ar: 'المصادقة الثنائية ومتعددة العوامل', cat: 'أمن البنوك والهوية', desc: 'طبقة تحقق إضافية لحماية الحسابات.' },
    { en: 'HMAC & TLS', ar: 'مصادقة الرسائل وتأمين النقل', cat: 'أمن البنوك والشبكات', desc: 'ضمان سلامة الرسائل وتشفير الاتصال عبر الشبكة.' },
    { en: 'SHA-256', ar: 'التجزئة الرقمية', cat: 'الهوية الرقمية', desc: 'تحويل البيانات إلى بصمة رقمية ثابتة الطول.' }
  ];

  function renderWiki() {
    const q = document.getElementById('wikiSearch').value.toLowerCase();
    document.getElementById('wikiList').innerHTML = terms
      .filter(t => t.en.toLowerCase().includes(q) || t.ar.includes(q) || t.desc.includes(q) || t.cat.includes(q))
      .map(t => `<div class="term-card"><div class="term-title"><span>${t.en} — ${t.ar}</span><span class="term-cat">${t.cat}</span></div><div style="font-size:0.88rem; color:#cbd5e1; margin-top:4px;">${t.desc}</div></div>`).join('');
  }

  function copyText(id) {
    const txt = document.getElementById(id).textContent;
    navigator.clipboard.writeText(txt).then(() => alert('تم النسخ'));
  }

  initCubeState();
  setupCubeDrag();
  renderCube3D();
  buildCustomMatrix();
  generateCode();
  renderWiki();
</script>
</body>
</html>
