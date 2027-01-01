"""An actual Monte Carlo estimate, deliberately paced for viewing the live board."""

import argparse
import math
import random
import time

from progress import Board


def main():
    ap = argparse.ArgumentParser(description="用随机采样演示面板更新")
    ap.add_argument("directory", help="新的演示目录")
    ap.add_argument("--delay", type=float, default=0.25, help="每次采样后等待的秒数")
    args = ap.parse_args()
    board = Board.create(
        args.directory,
        "用随机点估算圆周率",
        stages=["随机采样"],
        unit="个点",
        total=1_000_000,
        note="在单位正方形内随机取点，统计落入四分之一圆的比例。",
    )
    print(board.root / "index.html", flush=True)
    rng = random.Random(7)
    inside = 0
    for n in range(10_000, 1_000_001, 10_000):
        inside += sum(rng.random() ** 2 + rng.random() ** 2 <= 1 for _ in range(10_000))
        estimate = 4 * inside / n
        board.update(
            n,
            metrics={"π 估计值": estimate, "绝对误差": abs(estimate - math.pi)},
            note=f"累计 {n:,} 个点，估计值为 {estimate:.6f}。"
            if n in (100_000, 500_000)
            else "",
        )
        time.sleep(args.delay)
    print(board.finish(f"已采样 100 万个点，π 的估计值为 {estimate:.6f}。"))


if __name__ == "__main__":
    main()
