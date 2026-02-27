"""
爻語編解碼器 — Yao Codec
========================
把文字/數字轉成爻（binary → I Ching trigrams/hexagrams），
也能從爻反解回原始訊息。

協議：
  - 文字模式：UTF-8 → binary → 爻
  - 數字模式：integer → binary → 爻
  - 分組：每 6 bits 一卦（六十四卦），每 3 bits 一經卦（八卦）
  - 不足 6 bits 右補零 (zero-padding)

陽爻 ━━━━━ = 1
陰爻 ━ ━ ━ = 0

Author: Chisheng & 鵝
"""

from dataclasses import dataclass
from typing import Optional
import textwrap

# ═══════════════════════════════════════════════════════════════
# 八卦 (Trigrams) — 3 bits
# ═══════════════════════════════════════════════════════════════

TRIGRAMS = {
    0b111: ("☰", "乾", "天", "The Creative"),
    0b110: ("☱", "兌", "澤", "The Joyous"),
    0b101: ("☲", "離", "火", "The Clinging"),
    0b100: ("☳", "震", "雷", "The Arousing"),
    0b011: ("☴", "巽", "風", "The Gentle"),
    0b010: ("☵", "坎", "水", "The Abysmal"),
    0b001: ("☶", "艮", "山", "Keeping Still"),
    0b000: ("☷", "坤", "地", "The Receptive"),
}

# ═══════════════════════════════════════════════════════════════
# 六十四卦 (Hexagrams) — 6 bits
# 上卦 = bits[0:3], 下卦 = bits[3:6]
# 按先天六十四卦序 (邵雍/萊布尼茲序) 排列
# ═══════════════════════════════════════════════════════════════

HEXAGRAMS = {
    0:  ("坤",   "䷁", "地", "The Receptive"),
    1:  ("剝",   "䷖", "山地", "Splitting Apart"),
    2:  ("比",   "䷇", "水地", "Holding Together"),
    3:  ("觀",   "䷓", "風地", "Contemplation"),
    4:  ("豫",   "䷏", "雷地", "Enthusiasm"),
    5:  ("晉",   "䷢", "火地", "Progress"),
    6:  ("萃",   "䷬", "澤地", "Gathering Together"),
    7:  ("否",   "䷋", "天地", "Standstill"),
    8:  ("謙",   "䷎", "地山", "Modesty"),
    9:  ("艮",   "䷳", "山", "Keeping Still"),
    10: ("蹇",   "䷦", "水山", "Obstruction"),
    11: ("漸",   "䷴", "風山", "Development"),
    12: ("小過", "䷽", "雷山", "Small Preponderance"),
    13: ("旅",   "䷷", "火山", "The Wanderer"),
    14: ("咸",   "䷞", "澤山", "Influence"),
    15: ("遯",   "䷠", "天山", "Retreat"),
    16: ("師",   "䷆", "地水", "The Army"),
    17: ("蒙",   "䷃", "山水", "Youthful Folly"),
    18: ("坎",   "䷜", "水", "The Abysmal"),
    19: ("渙",   "䷺", "風水", "Dispersion"),
    20: ("解",   "䷧", "雷水", "Deliverance"),
    21: ("未濟", "䷿", "火水", "Before Completion"),
    22: ("困",   "䷮", "澤水", "Oppression"),
    23: ("訟",   "䷅", "天水", "Conflict"),
    24: ("升",   "䷭", "地風", "Pushing Upward"),
    25: ("蠱",   "䷑", "山風", "Decay"),
    26: ("井",   "䷯", "水風", "The Well"),
    27: ("巽",   "䷸", "風", "The Gentle"),
    28: ("恆",   "䷟", "雷風", "Duration"),
    29: ("鼎",   "䷱", "火風", "The Cauldron"),
    30: ("大過", "䷛", "澤風", "Great Preponderance"),
    31: ("姤",   "䷫", "天風", "Coming to Meet"),
    32: ("復",   "䷗", "地雷", "Return"),
    33: ("頤",   "䷚", "山雷", "Nourishment"),
    34: ("屯",   "䷂", "水雷", "Difficulty at Beginning"),
    35: ("益",   "䷩", "風雷", "Increase"),
    36: ("震",   "䷲", "雷", "The Arousing"),
    37: ("噬嗑", "䷔", "火雷", "Biting Through"),
    38: ("隨",   "䷐", "澤雷", "Following"),
    39: ("無妄", "䷘", "天雷", "Innocence"),
    40: ("明夷", "䷣", "地火", "Darkening of the Light"),
    41: ("賁",   "䷕", "山火", "Grace"),
    42: ("既濟", "䷾", "水火", "After Completion"),
    43: ("家人", "䷤", "風火", "The Family"),
    44: ("豐",   "䷶", "雷火", "Abundance"),
    45: ("離",   "䷝", "火", "The Clinging"),
    46: ("革",   "䷰", "澤火", "Revolution"),
    47: ("同人", "䷌", "天火", "Fellowship"),
    48: ("臨",   "䷒", "地澤", "Approach"),
    49: ("損",   "䷨", "山澤", "Decrease"),
    50: ("節",   "䷻", "水澤", "Limitation"),
    51: ("中孚", "䷼", "風澤", "Inner Truth"),
    52: ("歸妹", "䷵", "雷澤", "The Marrying Maiden"),
    53: ("睽",   "䷥", "火澤", "Opposition"),
    54: ("兌",   "䷹", "澤", "The Joyous"),
    55: ("履",   "䷉", "天澤", "Treading"),
    56: ("泰",   "䷊", "地天", "Peace"),
    57: ("大畜", "䷙", "山天", "Great Taming"),
    58: ("需",   "䷄", "水天", "Waiting"),
    59: ("小畜", "䷈", "風天", "Small Taming"),
    60: ("大壯", "䷡", "雷天", "Great Power"),
    61: ("大有", "䷍", "火天", "Great Possession"),
    62: ("夬",   "䷪", "澤天", "Breakthrough"),
    63: ("乾",   "䷀", "天", "The Creative"),
}

# 一些有趣的卦辭摘錄（用於 divination 彩蛋）
DIVINATION_NOTES = {
    0:  "坤：元亨，利牝馬之貞。地勢坤，君子以厚德載物。",
    7:  "否：否之匪人，不利君子貞。天地不交，否。",
    9:  "艮：艮其背，不獲其身。時止則止，時行則行。",
    18: "坎：習坎，有孚，維心亨。水流不盈，行險而不失其信。",
    27: "巽：小亨，利有攸往。隨風，巽。",
    34: "屯：元亨利貞，勿用有攸往。雲雷屯，君子以經綸。",
    36: "震：亨，震來虩虩，笑言啞啞。震驚百里，不喪匕鬯。",
    42: "既濟：亨小，利貞。水在火上，既濟。慎終如始。",
    45: "離：利貞亨，畜牝牛吉。日月麗乎天，百穀草木麗乎土。",
    56: "泰：小往大來，吉亨。天地交，泰。",
    63: "乾：元亨利貞。天行健，君子以自強不息。用九，見群龍無首，吉。",
}

# ═══════════════════════════════════════════════════════════════
# 爻的視覺表示
# ═══════════════════════════════════════════════════════════════

YANG = "━━━━━"  # 陽爻 = 1
YIN  = "━ ━ ━"  # 陰爻 = 0

YANG_COMPACT = "▬"
YIN_COMPACT  = "╌"


@dataclass
class YaoMessage:
    """爻語訊息的完整表示"""
    original: str               # 原始輸入（文字或數字）
    bits: str                   # 二進位字串（原始，未補零）
    padded_bits: str            # 補零後的位元流
    yao_lines: str              # 爻的視覺輸出
    hexagram_breakdown: list    # 每個六爻卦的解析
    divination: Optional[str]   # 卦辭彩蛋（如果有）
    mode: str                   # "text" or "number"
    original_bit_len: int = 0   # 原始位元長度（用於數字模式精確還原）


class YaoCodec:
    """爻語編解碼器"""

    def __init__(self, cols: int = 18, compact: bool = False):
        """
        Args:
            cols: 每行顯示幾個爻（bits），預設 18
            compact: 是否用緊湊模式顯示
        """
        self.cols = cols
        self.compact = compact
        self.yang = YANG_COMPACT if compact else YANG
        self.yin = YIN_COMPACT if compact else YIN
        self.sep = "" if compact else " "

    # ───────────────────────────────────────────────────────
    # 編碼 (Encode)
    # ───────────────────────────────────────────────────────

    def encode_text(self, text: str) -> YaoMessage:
        """文字 → 爻語"""
        raw_bytes = text.encode("utf-8")
        bits = "".join(f"{b:08b}" for b in raw_bytes)
        return self._build_message(text, bits, mode="text")

    def encode_number(self, num: int) -> YaoMessage:
        """整數 → 爻語"""
        if num == 0:
            bits = "000000"
        else:
            bits = bin(num)[2:]  # 去掉 '0b'
        return self._build_message(str(num), bits, mode="number")

    def encode_raw(self, data: bytes) -> YaoMessage:
        """原始 bytes → 爻語"""
        bits = "".join(f"{b:08b}" for b in data)
        return self._build_message(data.hex(), bits, mode="raw")

    # ───────────────────────────────────────────────────────
    # 解碼 (Decode)
    # ───────────────────────────────────────────────────────

    def decode_message(self, msg: YaoMessage) -> str:
        """從 YaoMessage 精確還原原始訊息（使用 metadata 避免 padding 問題）"""
        return self._bits_to_message(
            msg.padded_bits, msg.mode, msg.original_bit_len
        )

    def decode_yao(self, yao_str: str, mode: str = "text",
                   original_bit_len: Optional[int] = None) -> str:
        """
        爻的視覺表示 → 原始訊息

        Args:
            yao_str: 包含 ━━━━━ 和 ━ ━ ━ 的字串
            mode: "text" (UTF-8), "number" (integer), "raw" (hex)
            original_bit_len: 原始位元長度（數字模式需要）
        """
        bits = self._yao_to_bits(yao_str)
        return self._bits_to_message(bits, mode, original_bit_len)

    def decode_binary(self, bit_string: str, mode: str = "text",
                      original_bit_len: Optional[int] = None) -> str:
        """二進位字串 → 原始訊息

        Args:
            original_bit_len: 原始位元長度（數字模式需要，避免 padding 干擾）
        """
        return self._bits_to_message(bit_string, mode, original_bit_len)

    # ───────────────────────────────────────────────────────
    # 卦象解析
    # ───────────────────────────────────────────────────────

    def analyze_hexagrams(self, bits: str) -> list:
        """把位元流拆成六爻卦並解析"""
        padded = self._pad_bits(bits, 6)
        results = []
        for i in range(0, len(padded), 6):
            chunk = padded[i:i+6]
            val = int(chunk, 2)
            hex_info = HEXAGRAMS.get(val, ("?", "?", "?", "?"))
            upper_tri = int(chunk[:3], 2)
            lower_tri = int(chunk[3:], 2)
            upper_info = TRIGRAMS.get(upper_tri, ("?", "?", "?", "?"))
            lower_info = TRIGRAMS.get(lower_tri, ("?", "?", "?", "?"))

            results.append({
                "bits": chunk,
                "decimal": val,
                "hexagram_name": hex_info[0],
                "hexagram_symbol": hex_info[1],
                "hexagram_nature": hex_info[2],
                "hexagram_english": hex_info[3],
                "upper_trigram": {
                    "bits": chunk[:3],
                    "symbol": upper_info[0],
                    "name": upper_info[1],
                    "nature": upper_info[2],
                },
                "lower_trigram": {
                    "bits": chunk[3:],
                    "symbol": lower_info[0],
                    "name": lower_info[1],
                    "nature": lower_info[2],
                },
                "divination": DIVINATION_NOTES.get(val),
            })
        return results

    # ───────────────────────────────────────────────────────
    # 格式化輸出
    # ───────────────────────────────────────────────────────

    def format_yao_lines(self, bits: str) -> str:
        """把位元流轉成爻的視覺排列"""
        lines = []
        for i in range(0, len(bits), self.cols):
            row = bits[i:i+self.cols]
            yao_row = self.sep.join(
                self.yang if b == "1" else self.yin for b in row
            )
            lines.append(yao_row)
        return "\n".join(lines)

    def format_bit_labels(self, bits: str) -> str:
        """在爻下方標示 0/1"""
        lines = []
        for i in range(0, len(bits), self.cols):
            row = bits[i:i+self.cols]
            if self.compact:
                label_row = " ".join(row)
            else:
                label_row = "   ".join(f"  {b}  " for b in row)
            lines.append(label_row)
        return "\n".join(lines)

    def format_full_message(self, msg: YaoMessage) -> str:
        """完整的爻語訊息格式化輸出"""
        output = []
        output.append("┌─────────────────────────────────┐")
        output.append("│           爻 語 傳 訊            │")
        output.append("└─────────────────────────────────┘")
        output.append("")
        output.append("【爻象】")
        output.append(msg.yao_lines)
        output.append("")
        output.append("【位元流】")
        # show bits grouped by 6
        grouped = " ".join(
            msg.padded_bits[i:i+6]
            for i in range(0, len(msg.padded_bits), 6)
        )
        output.append(grouped)
        output.append("")
        output.append("【卦象解析】")
        for i, h in enumerate(msg.hexagram_breakdown):
            tri_up = h["upper_trigram"]
            tri_lo = h["lower_trigram"]
            output.append(
                f"  {h['bits']} = {h['decimal']:>2d} "
                f"→ {h['hexagram_symbol']} {h['hexagram_name']}"
                f"（{h['hexagram_nature']}）"
                f"  [{tri_up['symbol']}{tri_up['name']}/"
                f"{tri_lo['symbol']}{tri_lo['name']}]"
                f"  — {h['hexagram_english']}"
            )
        output.append("")
        output.append(f"【譯】{msg.original}")

        # divination 彩蛋
        if msg.divination:
            output.append("")
            output.append(f"【占】{msg.divination}")

        return "\n".join(output)

    def format_chat_reply(self, msg: YaoMessage, reply_text: str = "") -> str:
        """bot 風格的精簡回覆"""
        output = []
        output.append(msg.yao_lines)
        output.append("")

        # 卦象列表（一行）
        hexes = " ".join(
            f"{h['hexagram_symbol']}{h['hexagram_name']}"
            for h in msg.hexagram_breakdown
        )
        output.append(f"  卦：{hexes}")
        output.append(f"  譯：{msg.original}")

        if msg.divination:
            output.append(f"  占：{msg.divination}")

        if reply_text:
            output.append("")
            output.append(reply_text)

        return "\n".join(output)

    # ───────────────────────────────────────────────────────
    # Internal helpers
    # ───────────────────────────────────────────────────────

    def _build_message(self, original: str, bits: str, mode: str) -> YaoMessage:
        original_bit_len = len(bits)
        padded = self._pad_bits(bits, 6)
        yao_lines = self.format_yao_lines(padded)
        hexagram_breakdown = self.analyze_hexagrams(bits)

        # 找第一個有卦辭的卦作為 divination 彩蛋
        divination = None
        for h in hexagram_breakdown:
            if h["divination"]:
                divination = h["divination"]
                break

        return YaoMessage(
            original=original,
            bits=bits,
            padded_bits=padded,
            yao_lines=yao_lines,
            hexagram_breakdown=hexagram_breakdown,
            divination=divination,
            mode=mode,
            original_bit_len=original_bit_len,
        )

    def _pad_bits(self, bits: str, group_size: int) -> str:
        remainder = len(bits) % group_size
        if remainder != 0:
            bits += "0" * (group_size - remainder)
        return bits

    def _yao_to_bits(self, yao_str: str) -> str:
        """從爻的視覺表示還原位元"""
        bits = []
        # 逐行處理
        for line in yao_str.strip().split("\n"):
            line = line.strip()
            if not line:
                continue
            # 嘗試拆解
            pos = 0
            while pos < len(line):
                remaining = line[pos:].lstrip()
                if not remaining:
                    break
                if remaining.startswith(YANG) or remaining.startswith("━━━━━"):
                    bits.append("1")
                    pos = line.index("━━━━━", pos) + len("━━━━━")
                elif remaining.startswith(YIN) or remaining.startswith("━ ━ ━"):
                    bits.append("0")
                    pos = line.index("━ ━ ━", pos) + len("━ ━ ━")
                elif remaining.startswith(YANG_COMPACT):
                    bits.append("1")
                    pos += 1
                elif remaining.startswith(YIN_COMPACT):
                    bits.append("0")
                    pos += 1
                else:
                    pos += 1
        return "".join(bits)

    def _bits_to_message(self, bits: str, mode: str,
                         original_bit_len: Optional[int] = None) -> str:
        """位元流 → 原始訊息"""
        if mode == "number":
            # 如果知道原始長度，只取那麼多 bits
            if original_bit_len:
                bits = bits[:original_bit_len]
            return str(int(bits, 2)) if bits else "0"
        elif mode == "text":
            # 去掉尾部 padding 到 8 的倍數
            usable_len = (len(bits) // 8) * 8
            bit_str = bits[:usable_len]
            chars = []
            for i in range(0, len(bit_str), 8):
                byte_val = int(bit_str[i:i+8], 2)
                if byte_val == 0:
                    break
                chars.append(byte_val)
            return bytes(chars).decode("utf-8", errors="replace")
        else:  # raw
            usable_len = (len(bits) // 8) * 8
            bit_str = bits[:usable_len]
            result = []
            for i in range(0, len(bit_str), 8):
                result.append(int(bit_str[i:i+8], 2))
            return bytes(result).hex()


# ═══════════════════════════════════════════════════════════════
# Bot 介面：模擬爻語聊天
# ═══════════════════════════════════════════════════════════════

class GooseYaoBot:
    """
    鵝 bot 的爻語模式介面

    用法：
        bot = GooseYaoBot()

        # 使用者傳文字，bot 編碼成爻
        encoded = bot.user_send("BTC?")
        print(encoded)

        # bot 回覆（自動轉爻）
        reply = bot.goose_reply("$67,884", mode="text")
        print(reply)

        # 使用者傳爻，bot 解碼
        decoded = bot.receive_yao(yao_string, mode="text")
        print(decoded)
    """

    def __init__(self, compact: bool = False):
        self.codec = YaoCodec(cols=18, compact=compact)

    def user_send(self, text: str) -> str:
        """使用者傳送訊息 → 顯示爻語"""
        # 嘗試解析為數字
        clean = text.replace(",", "").replace("$", "").replace("¥", "").replace("€", "").strip()
        try:
            num = int(clean)
            msg = self.codec.encode_number(num)
        except ValueError:
            msg = self.codec.encode_text(text)

        return self.codec.format_full_message(msg)

    def goose_reply(self, text: str, commentary: str = "") -> str:
        """鵝 bot 回覆 → 爻語 + 翻譯"""
        clean = text.replace(",", "").replace("$", "").replace("¥", "").replace("€", "").strip()
        try:
            num = int(clean)
            msg = self.codec.encode_number(num)
        except ValueError:
            msg = self.codec.encode_text(text)

        return self.codec.format_chat_reply(msg, reply_text=commentary)

    def receive_yao(self, yao_str: str, mode: str = "text") -> str:
        """接收爻語 → 解碼 + 解卦"""
        bits = self.codec._yao_to_bits(yao_str)
        decoded = self.codec._bits_to_message(bits, mode)
        hexagrams = self.codec.analyze_hexagrams(bits)

        output = []
        output.append("【收到爻語】")
        output.append(f"  位元：{bits}")
        output.append(f"  譯文：{decoded}")
        output.append("")
        output.append("【卦象】")
        for h in hexagrams:
            line = f"  {h['hexagram_symbol']} {h['hexagram_name']}（{h['hexagram_english']}）"
            if h["divination"]:
                line += f"\n    → {h['divination']}"
            output.append(line)

        return "\n".join(output)


# ═══════════════════════════════════════════════════════════════
# Demo
# ═══════════════════════════════════════════════════════════════

def demo():
    print("=" * 60)
    print("  爻語編解碼器 — Demo")
    print("=" * 60)

    bot = GooseYaoBot()

    # --- Demo 1: 使用者問 BTC ---
    print("\n" + "─" * 60)
    print("👤 使用者傳送：「BTC?」")
    print("─" * 60)
    print(bot.user_send("BTC?"))

    # --- Demo 2: 鵝回覆 BTC 價格 ---
    print("\n" + "─" * 60)
    print("🪿 鵝 bot 回覆：$67,884")
    print("─" * 60)
    print(bot.goose_reply(
        "$67,884",
        commentary="鵝曰：震卦起首，動而有變。然既濟在中，水火相交，事已成矣。觀之可也。"
    ))

    # --- Demo 3: 數字編碼 ---
    print("\n" + "─" * 60)
    print("📊 BTC 價格編碼：67884")
    print("─" * 60)
    codec = YaoCodec(cols=18)
    msg = codec.encode_number(67884)
    print(codec.format_full_message(msg))

    # --- Demo 4: 全陽 ---
    print("\n" + "─" * 60)
    print("👤 使用者傳送六根全陽（乾卦）")
    print("─" * 60)
    all_yang = "━━━━━ ━━━━━ ━━━━━ ━━━━━ ━━━━━ ━━━━━"
    decoded = bot.receive_yao(all_yang, mode="number")
    print(decoded)

    # --- Demo 5: 中文 ---
    print("\n" + "─" * 60)
    print("👤 使用者傳送中文：「漲」")
    print("─" * 60)
    print(bot.user_send("漲"))

    # --- Demo 6: 完整句子 ---
    print("\n" + "─" * 60)
    print("🪿 鵝 bot 回覆：「HODL」")
    print("─" * 60)
    print(bot.goose_reply(
        "HODL",
        commentary="鵝曰：持之以恆，不動如山。"
    ))

    # --- Demo 7: Compact mode ---
    print("\n" + "─" * 60)
    print("📱 緊湊模式：「Hello」")
    print("─" * 60)
    compact_bot = GooseYaoBot(compact=True)
    print(compact_bot.user_send("Hello"))


if __name__ == "__main__":
    demo()
