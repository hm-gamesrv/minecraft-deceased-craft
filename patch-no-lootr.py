#!/usr/bin/env python3
"""将 DeceasedCraft Server Beta 5.11.22 新生成的 Lootr 箱子改为共享的原版箱子。

用法：python patch-no-lootr.py <DCTweaks_5.11.22.jar 的路径>

仅接受该服务端包的原始 JAR。保留方块状态和战利品引用，不修改已有区块。
成功后删除原 JAR，并在同目录生成 DCTweaks_5.11.22-no-lootr.jar。
保留 Lootr 模组及整合包原有配置。
"""
import hashlib
import json
from copy import copy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile


SOURCE_SHA256 = "5cd01f2f0813ac3e6df58760d2f83305ee5c22cde571b93887ee9213fda0ae8d"
PALETTE_PREFIX = "data/deceasedcraft/lostcities/palettes/"
ROTATABLE = "data/lostcities/tags/blocks/rotatable.json"
LOOTR_BLOCK = b'"block": "lootr:lootr_chest['
VANILLA_BLOCK = b'"block": "minecraft:chest['


def patch_jar(src_path, dst_path):
    src, dst = Path(src_path), Path(dst_path)
    if src.resolve() == dst.resolve() or (dst.exists() and src.samefile(dst)):
        raise ValueError("不能覆盖源文件")

    with src.open("rb") as source:
        digest = hashlib.sha256()
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
        if digest.hexdigest() != SOURCE_SHA256:
            raise ValueError("请使用 5.11.22 服务端包中未经修改的 DCTweaks_5.11.22.jar")

        palettes = chests = 0
        with TemporaryDirectory(dir=dst.parent) as tmp:
            output = Path(tmp) / "patched.jar"
            with ZipFile(source) as zin, ZipFile(output, "w") as zout:
                zout.comment = zin.comment
                for info in zin.infolist():
                    name = info.filename
                    data = zin.read(info)
                    if name.startswith(PALETTE_PREFIX) and name.endswith(".json"):
                        # 只替换 block 的方块 ID，保留状态、loot 路径及原始排版。
                        count = data.count(LOOTR_BLOCK)
                        if count:
                            data = data.replace(LOOTR_BLOCK, VANILLA_BLOCK)
                            json.loads(data)
                            palettes += 1
                            chests += count
                    elif name == ROTATABLE:
                        # Lost Cities 7.5.9 按此标签旋转方块，保留原有成员。
                        data = data.replace(
                            b'"lootr:lootr_chest",',
                            b'"lootr:lootr_chest",\r\n    "minecraft:chest",',
                        )
                        if json.loads(data)["values"].count("minecraft:chest") != 1:
                            raise ValueError("普通箱子的旋转标签校验失败")
                    zout.writestr(copy(info), data)

            if (palettes, chests) != (1212, 1628):
                raise ValueError(f"替换数量异常：{palettes} 个调色板，{chests} 处箱子")
            output.replace(dst)
    src.unlink()
    return palettes, chests


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2

    src = Path(sys.argv[1]).absolute()
    dst = src.with_name(src.stem + "-no-lootr.jar")
    try:
        patch_jar(src, dst)
    except (OSError, BadZipFile, ValueError) as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
