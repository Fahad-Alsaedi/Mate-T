import argparse
import json
import os
import time
from datetime import datetime, timedelta

import pandas as pd

mt5 = None


def setup_mt5(host: str = None, port: int = None, retries: int = 30, delay: int = 10):
    """Connect to native MT5 (Windows) or MT5 in Docker via mt5linux."""
    global mt5

    host = host or os.environ.get("MT5_HOST")
    port = int(port or os.environ.get("MT5_PORT", "8001"))

    if host:
        try:
            from mt5linux import MetaTrader5
        except ImportError:
            print("❌ حزمة mt5linux غير متوفرة — pip install mt5linux")
            return None

        for attempt in range(1, retries + 1):
            try:
                client = MetaTrader5(host=host, port=port)
                if client.initialize():
                    label = "Mac native" if host in ("localhost", "127.0.0.1") else "Docker"
                    print(f"✅ متصل بـ MT5 ({label}) ({host}:{port})")
                    mt5 = client
                    return mt5
            except Exception:
                pass
            print(f"⏳ انتظار MT5... ({attempt}/{retries})")
            time.sleep(delay)

        print("❌ فشل الاتصال بـ MT5")
        if host in ("localhost", "127.0.0.1"):
            print("   على Mac:")
            print("   1) افتح MetaTrader 5.app وسجّل الدخول للوسيط")
            print("   2) bash scripts/mt5_native_bridge.sh serve")
            print("   3) python mate.py --mac")
        else:
            print("   1) افتح http://localhost:3000 — Username: trader / Password: trader123")
            print("   2) سجّل الدخول لحساب الوسيط داخل MT5")
            print("   3) تحقق: docker logs mt5 | tail -20")
        return None

    try:
        import MetaTrader5 as native_mt5
    except ImportError:
        print("❌ حزمة MetaTrader5 غير متوفرة (Windows) أو استخدم Docker مع MT5_HOST")
        return None

    if native_mt5.initialize():
        print("✅ متصل بـ MetaTrader 5 بنجاح")
        mt5 = native_mt5
        return mt5

    print("❌ فشل الاتصال بـ MT5")
    return None


def shutdown_mt5():
    global mt5
    if mt5 is not None:
        mt5.shutdown()
        mt5 = None


class AdvancedCandleAnalyzer:
    def __init__(self):
        self.candle_memory = {}           # ذاكرة تصنيف الشموع
        self.manual_overrides = {}        # التعديل اليدوي
        self.global_index = 0
        self.balance_x_sign = -1          # الميزان: يبدأ بالسالب ويستمر
        self.freq_x_sign = 1              # التردد: يبدأ بالموجب ويستمر

    def connect_mt5(self, host: str = None, port: int = None):
        return setup_mt5(host=host, port=port) is not None

    @staticmethod
    def sample_candles(bars: int = 100, start: datetime = None) -> pd.DataFrame:
        """بيانات تجريبية للاختبار بدون MT5."""
        start = start or datetime(2026, 6, 26, 17, 0)
        rows = []
        price = 0.97950
        for i in range(bars):
            t = start + timedelta(minutes=i)
            drift = 0.00008 * ((i % 7) - 3)
            open_ = price
            close = price + drift
            high = max(open_, close) + 0.00015 * (1 + (i % 3))
            low = min(open_, close) - 0.00015 * (1 + ((i + 1) % 3))
            if i % 11 == 0:
                high = max(open_, close) + 0.00060
            if i % 13 == 0:
                low = min(open_, close) - 0.00060
            rows.append({"time": t, "open": open_, "high": high, "low": low, "close": close})
            price = close
        return pd.DataFrame(rows)

    def get_candles(self, symbol: str, timeframe: str, bars: int = 300):
        if mt5 is None:
            print("❌ MT5 غير متصل")
            return None

        tf_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "H6": mt5.TIMEFRAME_H6,
            "H8": mt5.TIMEFRAME_H8,
            "D1": mt5.TIMEFRAME_D1,
            "W1": mt5.TIMEFRAME_W1,
            "MN1": mt5.TIMEFRAME_MN1,
        }
        rates = mt5.copy_rates_from_pos(symbol, tf_map.get(timeframe, mt5.TIMEFRAME_H4), 0, bars)
        if rates is None or len(rates) == 0:
            print("❌ فشل جلب البيانات")
            return None
        df = pd.DataFrame(rates)
        df['time'] = pd.to_datetime(df['time'], unit='s')
        return df[['time', 'open', 'high', 'low', 'close']]

    def reduce_time(self, dt: datetime, timeframe: str) -> int:
        if timeframe in ["D1", "W1", "MN1"]:
            total = dt.day + dt.month + dt.year
        else:
            total = dt.day + dt.month + dt.year + dt.hour
        while total > 9:
            total = sum(int(d) for d in str(total))
        return total if total != 0 else 9

    def classify_candle(self, candle, candle_key: str = None):
        """تصنيف الشمعة + - x"""
        if candle_key and candle_key in self.manual_overrides:
            return self.manual_overrides[candle_key]
        if candle_key and candle_key in self.candle_memory:
            return self.candle_memory[candle_key]

        high = candle['high']
        low = candle['low']
        open_ = candle['open']
        close = candle['close']

        body = abs(close - open_)
        upper = high - max(open_, close)
        lower = min(open_, close) - low

        if upper > 2.5 * body and upper > lower * 1.8:
            sig = '-'
        elif lower > 2.5 * body and lower > upper * 1.8:
            sig = '+'
        else:
            sig = 'x'

        if candle_key:
            self.candle_memory[candle_key] = sig
        return sig

    def get_balance(self, index: int) -> int:
        if index < 1:
            index = 1
        cycle = ((index - 1) // 9) + 1
        pos = ((index - 1) % 9) + 1
        return pos * (10 ** (cycle - 1))

    def get_frequency(self, index: int) -> int:
        return ((index - 1) % 9) + 1

    def get_triangle(self, index: int) -> int:
        return ((index - 1) % 15) + 1

    def parse_input(self, line):
        numbers, types = [], []
        for token in line.split():
            if not token:
                continue
            token = token.strip()
            if 'x' in token.lower():
                num_str = ''.join(filter(str.isdigit, token))
                numbers.append(int(num_str) if num_str else 0)
                types.append('x')
            elif token.endswith('+'):
                numbers.append(int(token[:-1]))
                types.append('+')
            elif token.endswith('-'):
                numbers.append(int(token[:-1]))
                types.append('-')
            else:
                numbers.append(int(token))
                types.append('+')
        return numbers, types

    def calculate_groups(self, numbers, types, group_size=9, window_type="time"):
        results = []
        if len(numbers) < group_size:
            return results

        for start in range(len(numbers) - group_size + 1):
            total = 0
            x_sign = 1

            if window_type == "balance":
                x_sign = self.balance_x_sign
            elif window_type == "frequency":
                x_sign = self.freq_x_sign
            else:  # time or triangle
                x_sign = 1  # يبدأ كل نافذة بالموجب

            for j in range(group_size):
                num = numbers[start + j]
                t = types[start + j]
                if t == 'x':
                    total += num * x_sign
                    x_sign *= -1

                    # تحديث الإشارة المستمرة للميزان والتردد فقط
                    if window_type == "balance":
                        self.balance_x_sign = x_sign
                    elif window_type == "frequency":
                        self.freq_x_sign = x_sign
                elif t == '+':
                    total += num
                elif t == '-':
                    total -= num
            results.append(total)
        return results

    def analyze_sliding_windows(self, sequence: list, window_size=9, is_hourly=True):
        print("\n" + "=" * 90)
        for i in range(len(sequence) - window_size + 1):
            window = sequence[i:i + window_size]
            window_str = " ".join(window)

            print(f"\n========== النافذة {i + 1} ==========")
            print(f"البيانات: {window_str}")

            numbers, types = self.parse_input(window_str)

            bal = self.calculate_groups(numbers, types, window_size, "balance")
            freq = self.calculate_groups(numbers, types, window_size, "frequency")
            time_ = self.calculate_groups(numbers, types, window_size, "time")

            bal_r = [self.reduce_number(x) for x in bal]
            freq_r = [self.reduce_number(x) for x in freq]
            time_r = [self.reduce_number(x) for x in time_]

            print(f"** الاختزال الميزان:     {'.'.join(map(str, bal_r))}")
            print(f"** الاختزال التردد:      {'.'.join(map(str, freq_r))}")
            print(f"** الاختزال الوقت:       {'.'.join(map(str, time_r))}")

            if is_hourly:
                tri = self.calculate_groups(numbers, types, window_size, "triangle")
                tri_r = [self.reduce_number(x) for x in tri]
                print(f"** الاختزال المثلث:      {'.'.join(map(str, tri_r))}")

            print("=" * 90)

    def reduce_number(self, n):
        sign = -1 if n < 0 else 1
        n = abs(n)
        while n > 9:
            n = sum(int(d) for d in str(n))
        return sign * n if n != 0 else 9

    def save_memory(self):
        path = os.path.join(os.environ.get("DATA_DIR", "."), "candle_memory.json")
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self.candle_memory, f, ensure_ascii=False, indent=2)
        print(f"💾 تم حفظ ذاكرة الشموع ({path})")

    def load_memory(self):
        path = os.path.join(os.environ.get("DATA_DIR", "."), "candle_memory.json")
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                self.candle_memory = json.load(f)
            print(f"📂 تم تحميل الذاكرة ({path})")


def run_analysis(analyzer, df, symbol: str, timeframe: str):
    sequence = []
    print(f"\n=== تحليل {symbol} على {timeframe} ===\n")

    for _, row in df.iterrows():
        analyzer.global_index += 1
        key = f"{symbol}{timeframe}{analyzer.global_index}"
        sig = analyzer.classify_candle(row, key)

        time_num = analyzer.reduce_time(row['time'], timeframe)
        balance = analyzer.get_balance(analyzer.global_index)
        freq = analyzer.get_frequency(analyzer.global_index)
        triangle = analyzer.get_triangle(analyzer.global_index)

        entry = f"{time_num}{sig}"
        sequence.append(entry)

        print(
            f"شمعة {analyzer.global_index:3d} | وقت:{time_num} | "
            f"ميزان:{balance:6d} | تردد:{freq} | مثلث:{triangle} | نوع:{sig}"
        )

    analyzer.analyze_sliding_windows(
        sequence,
        window_size=9,
        is_hourly=("H" in timeframe),
    )
    analyzer.save_memory()
    return sequence


def run_self_test():
    analyzer = AdvancedCandleAnalyzer()
    assert analyzer.reduce_time(datetime(2026, 6, 26, 21, 0), "M1") == 9
    assert analyzer.get_balance(1) == 1
    assert analyzer.get_balance(10) == 10
    assert analyzer.get_frequency(9) == 9
    assert analyzer.get_frequency(10) == 1
    assert analyzer.reduce_number(18) == 9
    assert analyzer.reduce_number(-18) == -9

    pin_bar = {"open": 1.0, "close": 1.001, "high": 1.002, "low": 0.990}
    assert analyzer.classify_candle(pin_bar) == "+"

    shooting = {"open": 1.001, "close": 1.0, "high": 1.012, "low": 0.999}
    assert analyzer.classify_candle(shooting) == "-"

    doji = {"open": 1.0, "close": 1.0001, "high": 1.001, "low": 0.999}
    assert analyzer.classify_candle(doji) == "x"

    nums, types = analyzer.parse_input("3+ 5x 2-")
    assert nums == [3, 5, 2]
    assert types == ["+", "x", "-"]

    df = analyzer.sample_candles(bars=20)
    assert len(df) == 20
    assert set(df.columns) == {"time", "open", "high", "low", "close"}

    print("✅ جميع الاختبارات نجحت")


# ====================== التشغيل ======================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="محلل الشموع المتقدم")
    parser.add_argument("--test", action="store_true", help="تشغيل اختبار بدون MT5")
    parser.add_argument("--symbol", default="AUDCAD")
    parser.add_argument("--timeframe", default="M1")
    parser.add_argument("--bars", type=int, default=100)
    parser.add_argument("--mac", action="store_true", help="اتصال بـ MT5 Mac app (port 18813)")
    parser.add_argument("--mt5-host", default=os.environ.get("MT5_HOST"))
    parser.add_argument("--mt5-port", type=int, default=None)
    args = parser.parse_args()

    if args.mac:
        args.mt5_host = args.mt5_host or "localhost"
        args.mt5_port = args.mt5_port or int(os.environ.get("MT5_PORT", "18813"))
    else:
        args.mt5_port = args.mt5_port or int(os.environ.get("MT5_PORT", "8001"))

    if args.test:
        run_self_test()
        analyzer = AdvancedCandleAnalyzer()
        analyzer.load_memory()
        df = analyzer.sample_candles(bars=args.bars)
        run_analysis(analyzer, df, args.symbol, args.timeframe)
    else:
        analyzer = AdvancedCandleAnalyzer()
        if analyzer.connect_mt5(host=args.mt5_host, port=args.mt5_port):
            analyzer.load_memory()
            df = analyzer.get_candles(args.symbol, args.timeframe, bars=args.bars)
            if df is not None:
                run_analysis(analyzer, df, args.symbol, args.timeframe)
            shutdown_mt5()
