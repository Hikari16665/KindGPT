"""An actual Monte Carlo estimate, deliberately paced for viewing the live board."""

import argparse
import math
import random
import sys
import time

from progress import Board


def main():
    en = "--lang" in sys.argv[:-1] and sys.argv[sys.argv.index("--lang") + 1] == "en"
    ap = argparse.ArgumentParser(
        description=(
            "Demonstrate a live board with random sampling"
            if en
            else "用随机采样演示面板更新"
        )
    )
    ap.add_argument("directory", help=("new demo directory" if en else "新的演示目录"))
    ap.add_argument(
        "--delay",
        type=float,
        default=0.25,
        help=("pause after each sample in seconds" if en else "每次采样后等待的秒数"),
    )
    ap.add_argument("--lang", choices=["zh", "en"], default="zh")
    args = ap.parse_args()
    en = args.lang == "en"
    board = Board.create(
        args.directory,
        ("Estimating pi with random points" if en else "用随机点估算圆周率"),
        stages=[("Random sampling" if en else "随机采样")],
        unit=("points" if en else "个点"),
        total=1_000_000,
        lang=args.lang,
        note=(
            "Sample the unit square and count points inside a quarter circle."
            if en
            else "在单位正方形内随机取点，统计落入四分之一圆的比例。"
        ),
    )
    print(board.root / "index.html", flush=True)
    rng = random.Random(7)
    inside = 0
    for n in range(10_000, 1_000_001, 10_000):
        inside += sum(rng.random() ** 2 + rng.random() ** 2 <= 1 for _ in range(10_000))
        estimate = 4 * inside / n
        board.update(
            n,
            metrics={
                ("Estimate of π" if en else "π 估计值"): estimate,
                ("Absolute error" if en else "绝对误差"): abs(estimate - math.pi),
            },
            note=(
                f"{n:,} points sampled. Current estimate {estimate:.6f}."
                if en
                else f"累计 {n:,} 个点，估计值为 {estimate:.6f}。"
            )
            if n in (100_000, 500_000)
            else "",
        )
        time.sleep(args.delay)
    print(
        board.finish(
            f"After one million points, the estimate of pi is {estimate:.6f}."
            if en
            else f"已采样 100 万个点，π 的估计值为 {estimate:.6f}。"
        )
    )


if __name__ == "__main__":
    main()
