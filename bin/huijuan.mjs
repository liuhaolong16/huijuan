#!/usr/bin/env node
/**
 * 绘卷 CLI · Node 包装（技能包对外的统一入口）
 *
 * 为什么是包装而不是重写：内核是 Python（41 门判据 + 53 个工具函数，2.5k 行，零第三方依赖）。
 * 移植到 Node 属于另一件事；这个包装只做三件确定性的事：
 *   1) 找到可用的 Python 解释器（python3 / python / py -3 / $HUIJUAN_PYTHON）
 *   2) `version` 本地直接答（不依赖 Python，装完就能验）
 *   3) 其余子命令原样转发，退出码原样透出（不做 0 兜底）
 *
 * 契约：本文件只改变「怎么被调用」，不改变任何命令的语义与退出码。
 */
import { spawnSync } from 'node:child_process'
import { existsSync, readFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = path.dirname(fileURLToPath(import.meta.url))
const SKILL_ROOT = path.resolve(HERE, '..')
const argv = process.argv.slice(2)

function readVersion() {
  const vf = path.join(SKILL_ROOT, 'huijuan', 'VERSION')
  if (existsSync(vf)) {
    return readFileSync(vf, 'utf8').trim()
  }
  return '0.0.0'
}

function candidates() {
  const env = process.env.HUIJUAN_PYTHON
  const list = env ? [env] : []
  list.push('python3', 'python', 'py')
  return list
}

function tryPython() {
  for (const bin of candidates()) {
    const args = bin === 'py' ? ['-3', '-c', 'import sys;print(sys.version_info[0])'] : ['-c', 'import sys;print(sys.version_info[0])']
    const r = spawnSync(bin, args, { encoding: 'utf8' })
    if (r.status === 0 && String(r.stdout).trim() === '3') return bin
  }
  return null
}

if (argv[0] === 'version' || argv[0] === '--version' || argv[0] === '-v') {
  const p = tryPython()
  console.log(`huijuan-aigc-skill ${readVersion()}`)
  console.log(`python: ${p || '未找到（仅 version 可用；其余命令需要一个 Python 3.9+）'}`)
  process.exit(0)
}

if (argv.length === 0 || argv[0] === 'help' || argv[0] === '--help') {
  console.log(`绘卷 huijuan ${readVersion()}
用法：huijuan <命令> [参数]        （命令列表见 huijuan guide）
       huijuan version             只报版本与解释器，不需要 Python 参数
环境：HUIJUAN_PYTHON=解释器路径     指定 Python（默认 python3 / python / py -3）
说明：内核是 Python（无第三方依赖）；本包装只负责找解释器与转发，退出码原样透出。`)
  process.exit(0)
}

const py = tryPython()
if (!py) {
  console.error('✗ 找不到 Python 3。请安装 Python 3.9+，或设置 HUIJUAN_PYTHON 指向解释器。')
  console.error('  （只在需要跑命令时要求 Python；`huijuan version` 不需要。）')
  process.exit(3)
}

const env = { ...process.env, PYTHONPATH: [SKILL_ROOT, process.env.PYTHONPATH || ''].filter(Boolean).join(path.delimiter) }
const isPyLauncher = py === 'py'
const args = isPyLauncher ? ['-3', '-m', 'huijuan', ...argv] : ['-m', 'huijuan', ...argv]
const r = spawnSync(py, args, { cwd: SKILL_ROOT, env, stdio: 'inherit' })
if (r.error) {
  console.error('✗ 转发失败：' + r.error.message)
  process.exit(5)
}
process.exit(r.status === null ? 5 : r.status)
