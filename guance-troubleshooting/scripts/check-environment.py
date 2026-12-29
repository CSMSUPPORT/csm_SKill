#!/usr/bin/env python3
"""Read-only offline checks. --init exclusively creates a non-secret local map."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import sys

ROOT = Path(__file__).resolve().parent.parent
DEFAULT = Path.home() / ".config" / "guance-troubleshooting" / "workspace.yaml"
TEMPLATE = ROOT / "config" / "workspace.example.yaml"
ROLES = ("platform", "func", "overseas", "explicit", "dedicated", "customer")
FIELDS = {"role", "name", "site", "uuid", "index", "profile", "owl_host"}
TOP = {"version", "workspaces", "source_root", "reports_root", "browser"}
DOCS = ("architecture", "data-ingestion", "data-query", "func-scheduling",
        "log-to-metric", "monitor-alert", "rum")


class Invalid(Exception):
    pass


def require(condition, message):
    if not condition:
        raise Invalid(message)


def unique(pairs):
    result = {}
    for key, val in pairs:
        require(key not in result, "配置存在重复字段。")
        result[key] = val
    return result


def plain(val):
    return isinstance(val, str) and val.strip() == val and (not val or val.isprintable())


def load_config(path):
    try:
        cfg = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    except json.JSONDecodeError as err:
        raise Invalid(f"第 {err.lineno} 行第 {err.colno} 列格式错误。请保持模板的 JSON 语法。") from None
    require(isinstance(cfg, dict) and not set(cfg) - TOP, "顶层结构错误或有额外字段。请勿填写凭据。")
    require(type(cfg.get("version")) is int and cfg["version"] == 1, "需要 version 1。")
    require(isinstance(cfg.get("workspaces"), list), "workspaces 必须是列表。")
    for key in ("source_root", "reports_root", "browser"):
        require(plain(cfg.get(key, "")), f"{key} 应为无多余空白的字符串。")
    require(re.fullmatch(r"[a-zA-Z0-9_.-]+", cfg.get("browser", "auto")), "browser 应为工具名。")
    routes = []
    seen = set()
    for i, row in enumerate(cfg["workspaces"], 1):
        label = f"第 {i} 个空间"
        require(isinstance(row, dict) and not set(row) - FIELDS and all(plain(v) for v in row.values()),
                label + "有额外字段或非文本值。凭据仅存入 Owl。")
        require(row.get("role") in ROLES, label + "的 role 无效。")
        if not any(row.get(k) for k in ("site", "name", "uuid", "profile", "owl_host")):
            continue
        require(all(row.get(k) for k in ("site", "name", "uuid")), label + "缺少 site、name 或 uuid。")
        require(re.fullmatch(r"wksp_[0-9a-fA-F]{32}", row["uuid"]), label + "的 UUID 应为 wksp_ 加 32 位十六进制字符。")
        require(not row.get("owl_host") or re.fullmatch(r"[a-zA-Z0-9.-]+(?::[0-9]{1,5})?", row["owl_host"]),
                label + "的 owl_host 仅填写主机名及可选端口。")
        pair = (row["role"], row["uuid"].lower())
        require(pair not in seen, label + "的角色与 UUID 重复。")
        seen.add(pair)
        routes.append(row)
    return cfg, routes


def check_bundle():
    pages = [ROOT / "SKILL.md", ROOT / "references/setup.md"]
    pages += [ROOT / "references" / (n + ".md") for n in DOCS]
    pages += [ROOT / "cases" / (n + ".md") for n in ("data-ingestion", "data-query", "monitor-alert", "rum")]
    for p in pages:
        require(p.is_file() and p.stat().st_size, f"缺少 {p.name}，请完整解压。")
        for target in re.findall(r"\]\(([^)]+)\)", p.read_text(encoding="utf-8")):
            if not target.startswith(("https://", "http://", "#")):
                link = (p.parent / target.split("#")[0]).resolve()
                require(ROOT in link.parents and link.is_file(), f"{p.name} 中的本地链接失效。")
    require(TEMPLATE.is_file(), "配置模板缺失。")
    _, entries = load_config(TEMPLATE)
    require(not entries, "分发模板含已填写空间，请恢复空模板。")
    print("通过  技能、专题、案例、配置模板与文档链接完整，可离线分析。")


def skill_present(name):
    codex = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex").expanduser()
    roots = (ROOT.parent, codex / "skills", Path.home() / ".agents/skills")
    return any((base / name / "SKILL.md").is_file() for base in roots)


def main():
    parser = argparse.ArgumentParser(description="离线检查，不读取 Owl 凭据，不执行外部命令，不访问网络。")
    parser.add_argument("--config", type=Path, default=DEFAULT, help="只检查指定映射文件")
    parser.add_argument("--init", action="store_true", help="在默认位置创建空模板，已有文件保持不变")
    parser.add_argument("--require-owl", action="store_true", help="将缺少 Owl、本机配套技能或有效映射视为失败")
    args = parser.parse_args()
    path = args.config.expanduser()
    require(not args.init or path == DEFAULT, "--init 仅用于默认路径。")
    check_bundle()
    if args.init:
        path.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        try:
            with path.open("xb") as out:
                out.write(TEMPLATE.read_bytes())
            print("已创建  ~/.config/guance-troubleshooting/workspace.yaml，请按需填写。")
        except FileExistsError:
            print("保留  已有配置，未覆盖。")
    cfg, routes = {}, []
    if path.exists():
        cfg, routes = load_config(path)
    elif path != DEFAULT:
        raise Invalid("未找到指定的映射文件。")
    if routes:
        roles = ", ".join(f"{r} × {sum(x['role']==r for x in routes)}" for r in ROLES
                          if any(x["role"] == r for x in routes))
        print(f"通过  {len(routes)} 条候选入口，{roles}。")
    else:
        print("提示  未配置入口。可先离线使用，按需运行 --init 并填写本机映射。")
    owl = bool(shutil.which("owl"))
    diag = skill_present("owl-diagnostics")
    print("本地  Owl CLI " + ("已发现" if owl else "未发现") +
          "，owl-diagnostics " + ("已发现" if diag else "未在常用目录发现") + "。")
    if cfg.get("browser") == "ego":
        ok = shutil.which("ego-browser") and skill_present("ego-browser")
        print("可选  " + ("Ego 工具和技能已发现。" if ok else "请核对 ego-browser 命令与技能。"))
    for key in ("source_root", "reports_root"):
        if cfg.get(key) and not Path(cfg[key]).expanduser().is_dir():
            print(f"可选  {key} 目录不存在，不影响离线案例。")
    print("范围  未检查登录、云端权限、目标空间身份或数据覆盖。")
    if args.require_owl and not (owl and diag and routes):
        raise Invalid("Owl 本地依赖或入口映射不完整。")


if __name__ == "__main__":
    try:
        main()
    except Invalid as err:
        sys.exit("检查失败  " + str(err))
    except (OSError, UnicodeError, RecursionError, ValueError):
        sys.exit("检查失败  请核对文件权限、编码及配置格式。")
