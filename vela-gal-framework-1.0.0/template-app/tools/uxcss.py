"""极简 Vela .ux 样式解析：只处理本工程实际用到的写法。

支持：
  .cls { a: 1px; b: #fff; }
  .a { top: 1px; } .b { top: 2px; }      （同一行多个规则）
不支持嵌套 / 后代选择器（Vela 本身也不支持）。
"""
import io
import re

RULE = re.compile(r'\.([A-Za-z0-9_-]+)\s*\{([^}]*)\}')


def strip_comments(css):
    return re.sub(r'/\*[\s\S]*?\*/', ' ', css)


def parse_style(ux_text):
    """返回 {类名: {属性: 值字符串}}，后出现的同名类覆盖前面的（与 CSS 一致）。"""
    m = re.search(r'<style>([\s\S]*?)</style>', ux_text)
    if not m:
        return {}
    css = strip_comments(m.group(1))
    out = {}
    for name, body in RULE.findall(css):
        decls = out.setdefault(name, {})
        for part in body.split(';'):
            if ':' not in part:
                continue
            k, v = part.split(':', 1)
            decls[k.strip()] = v.strip()
    return out


def px(v):
    if v is None:
        return None
    m = re.match(r'^(-?\d+(?:\.\d+)?)px$', v.strip())
    return float(m.group(1)) if m else None


def template_classes(ux_text):
    """模板里用到的所有 class（含 {{}} 里的动态 class 无法静态解析，跳过）。"""
    m = re.search(r'<template>([\s\S]*?)</template>', ux_text)
    body = m.group(1) if m else ux_text
    names = set()
    for attr in re.findall(r'class="([^"]*)"', body):
        if '{{' in attr:
            continue
        for c in attr.split():
            names.add(c)
    return names
