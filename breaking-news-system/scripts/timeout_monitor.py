#!/usr/bin/env python3
"""
超时监控工具
用于监控任务执行时间，支持超时检查和跳过机制

设计说明：
- 本工具为无状态设计，每次调用独立运行
- 通过传入开始时间参数进行超时检查
- 适用于Skill的步骤式执行流程
"""

import argparse
import json
import time
import sys
from datetime import datetime
from typing import Dict, Optional


def start_timer(task_name: str) -> Dict:
    """
    启动计时，返回开始时间戳
    
    Args:
        task_name: 任务名称
        
    Returns:
        包含开始时间的字典
    """
    start_time = time.time()
    start_timestamp = datetime.now().isoformat()
    
    return {
        "task": task_name,
        "action": "start",
        "start_time": start_time,
        "start_timestamp": start_timestamp,
        "message": f"任务 '{task_name}' 计时开始：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "usage": f"请在后续步骤中使用此 start_time 值：{start_time}"
    }


def check_timeout(task_name: str, start_time: float, timeout_minutes: float) -> Dict:
    """
    检查任务是否超时
    
    Args:
        task_name: 任务名称
        start_time: 开始时间戳（由 start_timer 返回）
        timeout_minutes: 超时时间（分钟）
        
    Returns:
        包含超时检查结果的字典
    """
    current_time = time.time()
    elapsed_minutes = (current_time - start_time) / 60
    
    is_timeout = elapsed_minutes > timeout_minutes
    should_skip = is_timeout
    
    result = {
        "task": task_name,
        "action": "check",
        "is_timeout": is_timeout,
        "should_skip": should_skip,
        "elapsed_minutes": round(elapsed_minutes, 2),
        "timeout_limit": timeout_minutes,
        "remaining_minutes": round(max(0, timeout_minutes - elapsed_minutes), 2),
        "start_time": start_time,
        "check_timestamp": datetime.now().isoformat()
    }
    
    if is_timeout:
        result["message"] = f"⚠️ 任务 '{task_name}' 已超时（耗时 {elapsed_minutes:.2f} 分钟，超时限制 {timeout_minutes} 分钟），建议跳过此步骤"
        result["recommendation"] = "跳过当前步骤，进入下一步骤"
    else:
        result["message"] = f"✓ 任务 '{task_name}' 运行正常（已耗时 {elapsed_minutes:.2f} 分钟，剩余 {result['remaining_minutes']:.2f} 分钟）"
        result["recommendation"] = "继续执行当前步骤"
    
    return result


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="超时监控工具 - 用于Skill步骤的超时检查",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例：
  1. 开始计时：
     python timeout_monitor.py --start --task "topic_selection"
     
  2. 检查超时（使用步骤1返回的start_time）：
     python timeout_monitor.py --check --task "topic_selection" --start-time 1234567890.123 --timeout 15

注意：
  - start_timer 返回的 start_time 值需要在后续步骤中使用
  - 超时时间单位为分钟
        """
    )
    
    # 互斥参数组
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--start", action="store_true", help="启动计时")
    group.add_argument("--check", action="store_true", help="检查是否超时")
    
    # 任务名称参数
    parser.add_argument("--task", required=True, help="任务名称")
    
    # 检查超时需要的参数
    parser.add_argument("--start-time", type=float, help="开始时间戳（由 --start 返回）")
    parser.add_argument("--timeout", type=float, help="超时时间（分钟）")
    
    args = parser.parse_args()
    
    # 根据参数执行不同操作
    if args.start:
        result = start_timer(args.task)
    elif args.check:
        if args.start_time is None:
            result = {
                "error": "--check 操作需要 --start-time 参数",
                "hint": "请先使用 --start 获取开始时间"
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))
            sys.exit(1)
        if args.timeout is None:
            result = {
                "error": "--check 操作需要 --timeout 参数",
                "hint": "请指定超时时间（分钟）"
            }
            print(json.dumps(result, ensure_ascii=False, indent=2))
            sys.exit(1)
        result = check_timeout(args.task, args.start_time, args.timeout)
    else:
        result = {"error": "未知操作"}
    
    # 输出结果
    print(json.dumps(result, ensure_ascii=False, indent=2))
    
    # 如果超时，返回非零退出码
    if result.get("is_timeout", False):
        sys.exit(1)


if __name__ == "__main__":
    main()
