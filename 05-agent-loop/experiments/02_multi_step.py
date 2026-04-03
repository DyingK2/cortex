"""
实验 02 — 多步任务：模型自主规划执行步骤

给模型一组"数据查询"工具，让它完成一个需要多步推理的任务。
模型必须：先查数据 → 分析结果 → 决定下一步查什么 → 最终汇总回答。

关键观察：模型不是一次拿到所有信息，而是像人一样一步步探索。
每一步的工具结果会影响下一步的决策——这就是 agent 的"自主性"。

依赖：pip install requests
环境变量：DEEPSEEK_API_KEY

观察要点：
- 模型如何把一个大任务分解成多个小步骤
- 每步的工具选择如何受前一步结果的影响
- 模型在 content 里可能会"自言自语"（推理过程），也可能直接调工具
- 消息列表的增长模式——每轮加 2-3 条消息
"""

import json
import os
import sys

import requests

API_KEY = os.environ.get("DEEPSEEK_API_KEY")
if not API_KEY:
    print("错误：请设置环境变量 DEEPSEEK_API_KEY")
    print("  export DEEPSEEK_API_KEY='your-key-here'")
    sys.exit(1)

BASE_URL = "https://api.deepseek.com/v1"
MAX_ITERATIONS = 15

# ── 模拟一个小型"公司数据库" ────────────────────────────────
# 模型不知道这些数据，必须通过工具一步步查

EMPLOYEES = {
    "E001": {"name": "张伟", "department": "工程部", "role": "高级工程师", "salary": 35000},
    "E002": {"name": "李娜", "department": "工程部", "role": "工程经理", "salary": 45000},
    "E003": {"name": "王强", "department": "市场部", "role": "市场专员", "salary": 20000},
    "E004": {"name": "赵敏", "department": "市场部", "role": "市场总监", "salary": 50000},
    "E005": {"name": "刘洋", "department": "工程部", "role": "初级工程师", "salary": 18000},
    "E006": {"name": "陈晨", "department": "财务部", "role": "财务主管", "salary": 38000},
}

DEPARTMENTS = {
    "工程部": {"head": "E002", "budget": 500000, "headcount": 3},
    "市场部": {"head": "E004", "budget": 300000, "headcount": 2},
    "财务部": {"head": "E006", "budget": 200000, "headcount": 1},
}

PROJECTS = {
    "P001": {"name": "新官网重构", "department": "工程部", "status": "进行中", "members": ["E001", "E005"]},
    "P002": {"name": "Q2 营销活动", "department": "市场部", "status": "规划中", "members": ["E003"]},
    "P003": {"name": "内部系统升级", "department": "工程部", "status": "已完成", "members": ["E001", "E002"]},
}


# ── 工具实现 ─────────────────────────────────────────────
def list_departments():
    """列出所有部门及基本信息"""
    return {
        name: {"head": info["head"], "headcount": info["headcount"]}
        for name, info in DEPARTMENTS.items()
    }


def get_department_details(department):
    """获取部门详细信息"""
    if department not in DEPARTMENTS:
        return {"error": f"部门 '{department}' 不存在"}
    info = DEPARTMENTS[department]
    return {"department": department, **info}


def get_employee(employee_id):
    """获取员工详细信息"""
    if employee_id not in EMPLOYEES:
        return {"error": f"员工 '{employee_id}' 不存在"}
    return {"id": employee_id, **EMPLOYEES[employee_id]}


def list_projects(department=None, status=None):
    """列出项目，可按部门或状态筛选"""
    results = []
    for pid, proj in PROJECTS.items():
        if department and proj["department"] != department:
            continue
        if status and proj["status"] != status:
            continue
        results.append({"id": pid, **proj})
    return results


TOOL_REGISTRY = {
    "list_departments": list_departments,
    "get_department_details": get_department_details,
    "get_employee": get_employee,
    "list_projects": list_projects,
}

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_departments",
            "description": "列出公司所有部门的名称、负责人 ID 和人数",
            "parameters": {
                "type": "object",
                "properties": {},
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_department_details",
            "description": "获取指定部门的详细信息，包括负责人、预算、人数",
            "parameters": {
                "type": "object",
                "properties": {
                    "department": {
                        "type": "string",
                        "description": "部门名称，如 '工程部'",
                    }
                },
                "required": ["department"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_employee",
            "description": "根据员工 ID 获取员工的详细信息（姓名、部门、职位、薪资）",
            "parameters": {
                "type": "object",
                "properties": {
                    "employee_id": {
                        "type": "string",
                        "description": "员工 ID，如 'E001'",
                    }
                },
                "required": ["employee_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_projects",
            "description": "列出项目，可选按部门或状态筛选。返回项目名称、所属部门、状态和成员 ID 列表",
            "parameters": {
                "type": "object",
                "properties": {
                    "department": {
                        "type": "string",
                        "description": "按部门筛选（可选）",
                    },
                    "status": {
                        "type": "string",
                        "description": "按状态筛选：'进行中'、'规划中'、'已完成'（可选）",
                    },
                },
            },
        },
    },
]


# ── API 调用 ─────────────────────────────────────────────
def chat(messages, tools=None):
    response = requests.post(
        f"{BASE_URL}/chat/completions",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
        json={
            "model": "deepseek-chat",
            "messages": messages,
            **({"tools": tools} if tools else {}),
        },
        timeout=30,
    )
    if response.status_code != 200:
        print(f"API 错误 ({response.status_code}): {response.text}")
        sys.exit(1)
    return response.json()


# ── Agent Loop ───────────────────────────────────────────
def run_agent(user_message):
    messages = [{"role": "user", "content": user_message}]

    print("=" * 60)
    print(f"任务: {user_message}")
    print("=" * 60)

    iteration = 0
    while iteration < MAX_ITERATIONS:
        iteration += 1
        print(f"\n── 第 {iteration} 轮 ──")

        data = chat(messages, tools=TOOLS)
        choice = data["choices"][0]
        assistant_msg = choice["message"]
        finish_reason = choice["finish_reason"]

        messages.append(assistant_msg)

        # 如果模型有文本输出（推理过程），打印出来
        if assistant_msg.get("content"):
            print(f"模型思考: {assistant_msg['content'][:200]}")

        if finish_reason == "stop":
            print(f"\n{'─' * 40}")
            print(f"最终回答:\n{assistant_msg['content']}")
            break

        if finish_reason == "length":
            print("\n⚠ Token 用完，被截断。")
            break

        tool_calls = assistant_msg.get("tool_calls", [])
        print(f"工具调用: {len(tool_calls)} 个")

        for tc in tool_calls:
            func_name = tc["function"]["name"]
            func_args = json.loads(tc["function"]["arguments"])

            print(f"  → {func_name}({json.dumps(func_args, ensure_ascii=False)})")

            if func_name in TOOL_REGISTRY:
                result = TOOL_REGISTRY[func_name](**func_args)
            else:
                result = {"error": f"未知工具: {func_name}"}

            print(f"    ← {json.dumps(result, ensure_ascii=False)[:150]}")

            messages.append({
                "role": "tool",
                "tool_call_id": tc["id"],
                "content": json.dumps(result, ensure_ascii=False),
            })
    else:
        print(f"\n⚠ 达到最大迭代次数 ({MAX_ITERATIONS})，强制停止。")

    print(f"\n总迭代: {iteration} | 消息数: {len(messages)}")


def main():
    # 这个任务需要多步：
    # 1. 先查部门列表
    # 2. 查工程部的详情（拿到负责人 ID）
    # 3. 查负责人的详细信息
    # 4. 查工程部正在进行的项目
    # 5. 查项目成员的信息
    # 6. 汇总回答
    run_agent(
        "帮我整理一份工程部的概况报告：包括部门负责人是谁（要名字不要 ID）、"
        "目前有几个人、预算多少、正在进行的项目有哪些、每个项目有哪些成员参与。"
    )


if __name__ == "__main__":
    main()
