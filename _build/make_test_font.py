# -*- coding: utf-8 -*-
"""生成两个只含少量汉字的小 TTF，供离线测试"字体解密 / 换字体重新解密"用。"""
import base64
import io
import os

from fontTools.ttLib import TTFont
from fontTools import subset

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = r"C:\Windows\Fonts\msyh.ttc"


def build(chars, out_name):
    f = TTFont(SRC, fontNumber=0)
    opts = subset.Options()
    opts.name_IDs = ["*"]
    opts.notdef_outline = True
    opts.recalc_bounds = True
    opts.drop_tables += ["DSIG"]
    sub = subset.Subsetter(options=opts)
    sub.populate(text=chars)
    sub.subset(f)
    buf = io.BytesIO()
    f.save(buf)
    data = base64.b64encode(buf.getvalue()).decode("ascii")
    path = os.path.join(HERE, out_name)
    with io.open(path, "w", encoding="utf-8") as out:
        out.write(data)
    print(out_name, "ttf bytes:", len(buf.getvalue()), "b64:", len(data), "chars:", chars)


build("\u5b89\u5168", "test_font_a.b64")   # 安 全
build("\u6b63\u786e", "test_font_b.b64")   # 正 确
