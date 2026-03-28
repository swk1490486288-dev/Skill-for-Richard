#!/usr/bin/env python3
"""
大模型统一适配器
支持多厂商LLM API接入，提供统一的调用接口

支持的大模型：
- OpenAI (GPT-4, GPT-3.5)
- Anthropic (Claude 3.5, Claude 3)
- 百度文心 (ERNIE-4.0, ERNIE-3.5)
- 阿里通义 (Qwen-Max, Qwen-Plus)
- 智谱AI (GLM-4, GLM-3)
- DeepSeek (DeepSeek-Chat, DeepSeek-Coder)

使用说明：
1. 首次使用需配置对应厂商的API Key
2. 调用时指定provider和model参数
3. 返回统一的响应格式

凭证配置：
- OpenAI: COZE_OPENAI_LLM_<skill_id>
- Anthropic: COZE_ANTHROPIC_LLM_<skill_id>
- 百度文心: COZE_WENXIN_LLM_<skill_id>
- 阿里通义: COZE_QWEN_LLM_<skill_id>
- 智谱AI: COZE_ZHIPU_LLM_<skill_id>
- DeepSeek: COZE_DEEPSEEK_LLM_<skill_id>
"""

import argparse
import json
import os
import sys
from typing import Dict, List, Optional, Any
from datetime import datetime

# 使用coze_workload_identity的requests处理认证
try:
    from coze_workload_identity import requests
except ImportError:
    import requests

# Skill ID - 构建时确定
SKILL_ID = "7622186505380954175"

# 支持的大模型配置
LLM_PROVIDERS = {
    "openai": {
        "name": "OpenAI",
        "base_url": "https://api.openai.com/v1",
        "models": ["gpt-4", "gpt-4-turbo", "gpt-4o", "gpt-4o-mini", "gpt-3.5-turbo"],
        "default_model": "gpt-4o",
        "credential_key": f"COZE_OPENAI_LLM_{SKILL_ID}",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer "
    },
    "anthropic": {
        "name": "Anthropic",
        "base_url": "https://api.anthropic.com/v1",
        "models": ["claude-3-5-sonnet-latest", "claude-3-opus-latest", "claude-3-sonnet-20240229", "claude-3-haiku-20240307"],
        "default_model": "claude-3-5-sonnet-latest",
        "credential_key": f"COZE_ANTHROPIC_LLM_{SKILL_ID}",
        "auth_header": "x-api-key",
        "auth_prefix": ""
    },
    "wenxin": {
        "name": "百度文心",
        "base_url": "https://aip.baidubce.com/rpc/2.0/ai_custom/v1/wenxinworkshop/chat",
        "models": ["ernie-4.0-8k", "ernie-4.0", "ernie-3.5-8k", "ernie-3.5"],
        "default_model": "ernie-4.0-8k",
        "credential_key": f"COZE_WENXIN_LLM_{SKILL_ID}",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer ",
        "note": "文心需要API Key和Secret Key，格式：API_KEY:SECRET_KEY"
    },
    "qwen": {
        "name": "阿里通义",
        "base_url": "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
        "models": ["qwen-max", "qwen-max-longcontext", "qwen-plus", "qwen-turbo"],
        "default_model": "qwen-max",
        "credential_key": f"COZE_QWEN_LLM_{SKILL_ID}",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer "
    },
    "zhipu": {
        "name": "智谱AI",
        "base_url": "https://open.bigmodel.cn/api/paas/v4/chat/completions",
        "models": ["glm-4", "glm-4-plus", "glm-4-air", "glm-3-turbo"],
        "default_model": "glm-4",
        "credential_key": f"COZE_ZHIPU_LLM_{SKILL_ID}",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer "
    },
    "deepseek": {
        "name": "DeepSeek",
        "base_url": "https://api.deepseek.com/v1",
        "models": ["deepseek-chat", "deepseek-coder"],
        "default_model": "deepseek-chat",
        "credential_key": f"COZE_DEEPSEEK_LLM_{SKILL_ID}",
        "auth_header": "Authorization",
        "auth_prefix": "Bearer "
    }
}


def get_credential(provider: str) -> Optional[str]:
    """获取指定厂商的API凭证"""
    config = LLM_PROVIDERS.get(provider)
    if not config:
        return None
    return os.getenv(config["credential_key"])


def list_providers() -> Dict:
    """列出所有支持的大模型厂商"""
    providers = []
    for key, config in LLM_PROVIDERS.items():
        providers.append({
            "id": key,
            "name": config["name"],
            "models": config["models"],
            "default_model": config["default_model"],
            "configured": bool(get_credential(key))
        })
    return {
        "providers": providers,
        "total": len(providers),
        "configured_count": sum(1 for p in providers if p["configured"])
    }


def check_provider_status(provider: str) -> Dict:
    """检查指定厂商的配置状态"""
    config = LLM_PROVIDERS.get(provider)
    if not config:
        return {
            "error": f"不支持的厂商: {provider}",
            "supported_providers": list(LLM_PROVIDERS.keys())
        }
    
    credential = get_credential(provider)
    return {
        "provider": provider,
        "name": config["name"],
        "configured": bool(credential),
        "models": config["models"],
        "default_model": config["default_model"],
        "message": "已配置" if credential else "未配置，请使用 skill_credentials 工具配置"
    }


def call_openai(prompt: str, model: str, credential: str, config: Dict, **kwargs) -> Dict:
    """调用OpenAI API"""
    url = f"{config['base_url']}/chat/completions"
    headers = {
        "Content-Type": "application/json",
        config["auth_header"]: f"{config['auth_prefix']}{credential}"
    }
    
    messages = kwargs.get("messages", [{"role": "user", "content": prompt}])
    
    data = {
        "model": model,
        "messages": messages,
        "temperature": kwargs.get("temperature", 0.7),
        "max_tokens": kwargs.get("max_tokens", 4096)
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=60)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        result = response.json()
        return {
            "success": True,
            "provider": "openai",
            "model": model,
            "content": result["choices"][0]["message"]["content"],
            "usage": result.get("usage", {}),
            "raw_response": result
        }
    except Exception as e:
        return {"error": f"调用失败: {str(e)}"}


def call_anthropic(prompt: str, model: str, credential: str, config: Dict, **kwargs) -> Dict:
    """调用Anthropic API"""
    url = f"{config['base_url']}/messages"
    headers = {
        "Content-Type": "application/json",
        "x-api-key": credential,
        "anthropic-version": "2023-06-01"
    }
    
    messages = kwargs.get("messages", [{"role": "user", "content": prompt}])
    
    data = {
        "model": model,
        "messages": messages,
        "max_tokens": kwargs.get("max_tokens", 4096)
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=60)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        result = response.json()
        return {
            "success": True,
            "provider": "anthropic",
            "model": model,
            "content": result["content"][0]["text"],
            "usage": result.get("usage", {}),
            "raw_response": result
        }
    except Exception as e:
        return {"error": f"调用失败: {str(e)}"}


def call_wenxin(prompt: str, model: str, credential: str, config: Dict, **kwargs) -> Dict:
    """调用百度文心API"""
    # 文心的凭证格式为 API_KEY:SECRET_KEY
    try:
        api_key, secret_key = credential.split(":")
    except ValueError:
        return {"error": "文心凭证格式错误，应为 API_KEY:SECRET_KEY"}
    
    # 获取access_token
    token_url = f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={api_key}&client_secret={secret_key}"
    
    try:
        token_response = requests.post(token_url, timeout=30)
        if token_response.status_code >= 400:
            return {"error": "获取access_token失败"}
        
        access_token = token_response.json()["access_token"]
        
        # 模型映射
        model_map = {
            "ernie-4.0-8k": "completions_pro",
            "ernie-4.0": "completions_pro",
            "ernie-3.5-8k": "completions",
            "ernie-3.5": "completions"
        }
        endpoint = model_map.get(model, "completions_pro")
        
        url = f"{config['base_url']}/{endpoint}?access_token={access_token}"
        headers = {"Content-Type": "application/json"}
        
        data = {
            "messages": [{"role": "user", "content": prompt}],
            "temperature": kwargs.get("temperature", 0.7)
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=60)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        result = response.json()
        return {
            "success": True,
            "provider": "wenxin",
            "model": model,
            "content": result.get("result", ""),
            "usage": result.get("usage", {}),
            "raw_response": result
        }
    except Exception as e:
        return {"error": f"调用失败: {str(e)}"}


def call_qwen(prompt: str, model: str, credential: str, config: Dict, **kwargs) -> Dict:
    """调用阿里通义API"""
    url = config["base_url"]
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {credential}"
    }
    
    data = {
        "model": model,
        "input": {
            "messages": [{"role": "user", "content": prompt}]
        },
        "parameters": {
            "temperature": kwargs.get("temperature", 0.7)
        }
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=60)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        result = response.json()
        return {
            "success": True,
            "provider": "qwen",
            "model": model,
            "content": result["output"]["text"],
            "usage": result.get("usage", {}),
            "raw_response": result
        }
    except Exception as e:
        return {"error": f"调用失败: {str(e)}"}


def call_zhipu(prompt: str, model: str, credential: str, config: Dict, **kwargs) -> Dict:
    """调用智谱AI API"""
    url = config["base_url"]
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {credential}"
    }
    
    data = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": kwargs.get("temperature", 0.7),
        "max_tokens": kwargs.get("max_tokens", 4096)
    }
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=60)
        if response.status_code >= 400:
            return {"error": f"API请求失败: {response.status_code}", "detail": response.text}
        
        result = response.json()
        return {
            "success": True,
            "provider": "zhipu",
            "model": model,
            "content": result["choices"][0]["message"]["content"],
            "usage": result.get("usage", {}),
            "raw_response": result
        }
    except Exception as e:
        return {"error": f"调用失败: {str(e)}"}


def call_deepseek(prompt: str, model: str, credential: str, config: Dict, **kwargs) -> Dict:
    """调用DeepSeek API（兼容OpenAI格式）"""
    return call_openai(prompt, model, credential, config, **kwargs)


def call_llm(provider: str, prompt: str, model: Optional[str] = None, **kwargs) -> Dict:
    """
    统一的大模型调用接口
    
    Args:
        provider: 厂商ID (openai/anthropic/wenxin/qwen/zhipu/deepseek)
        prompt: 提示词
        model: 模型名称（可选，默认使用厂商默认模型）
        **kwargs: 其他参数（temperature, max_tokens, messages等）
        
    Returns:
        统一格式的响应字典
    """
    config = LLM_PROVIDERS.get(provider)
    if not config:
        return {
            "error": f"不支持的厂商: {provider}",
            "supported_providers": list(LLM_PROVIDERS.keys())
        }
    
    credential = get_credential(provider)
    if not credential:
        return {
            "error": f"厂商 {config['name']} 未配置凭证",
            "hint": f"请使用 skill_credentials 工具配置 {config['name']} 的API Key",
            "credential_key": config["credential_key"]
        }
    
    # 使用默认模型或指定模型
    actual_model = model or config["default_model"]
    
    # 路由到对应厂商的调用函数
    call_functions = {
        "openai": call_openai,
        "anthropic": call_anthropic,
        "wenxin": call_wenxin,
        "qwen": call_qwen,
        "zhipu": call_zhipu,
        "deepseek": call_deepseek
    }
    
    call_func = call_functions.get(provider)
    if not call_func:
        return {"error": f"厂商 {provider} 的调用函数未实现"}
    
    return call_func(prompt, actual_model, credential, config, **kwargs)


def chat(provider: str, messages: List[Dict], model: Optional[str] = None, **kwargs) -> Dict:
    """
    多轮对话接口
    
    Args:
        provider: 厂商ID
        messages: 消息列表 [{"role": "user/assistant/system", "content": "..."}]
        model: 模型名称
        **kwargs: 其他参数
        
    Returns:
        统一格式的响应字典
    """
    return call_llm(provider, prompt="", model=model, messages=messages, **kwargs)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="大模型统一适配器 - 支持多厂商LLM API接入",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例：
  1. 列出所有支持的厂商：
     python llm_adapter.py --list-providers
     
  2. 检查厂商配置状态：
     python llm_adapter.py --check-provider openai
     
  3. 调用大模型（简单提示）：
     python llm_adapter.py --call --provider openai --prompt "你好，请介绍一下自己"
     
  4. 调用大模型（指定模型）：
     python llm_adapter.py --call --provider anthropic --model claude-3-5-sonnet-latest --prompt "分析当前国际局势"
     
  5. 多轮对话：
     python llm_adapter.py --chat --provider openai --messages '[{"role":"user","content":"你好"},{"role":"assistant","content":"你好！有什么可以帮你的？"},{"role":"user","content":"请写一篇新闻"}]'

凭证配置：
  使用 skill_credentials 工具配置对应厂商的API Key：
  - OpenAI: credential_name="openai_llm"
  - Anthropic: credential_name="anthropic_llm"
  - 百度文心: credential_name="wenxin_llm" (格式: API_KEY:SECRET_KEY)
  - 阿里通义: credential_name="qwen_llm"
  - 智谱AI: credential_name="zhipu_llm"
  - DeepSeek: credential_name="deepseek_llm"
        """
    )
    
    # 互斥参数组
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list-providers", action="store_true", help="列出所有支持的厂商")
    group.add_argument("--check-provider", type=str, metavar="PROVIDER", help="检查指定厂商的配置状态")
    group.add_argument("--call", action="store_true", help="调用大模型（简单提示）")
    group.add_argument("--chat", action="store_true", help="多轮对话")
    
    # 调用参数
    parser.add_argument("--provider", type=str, help="厂商ID")
    parser.add_argument("--model", type=str, help="模型名称")
    parser.add_argument("--prompt", type=str, help="提示词")
    parser.add_argument("--messages", type=str, help="消息列表（JSON格式）")
    parser.add_argument("--temperature", type=float, default=0.7, help="温度参数")
    parser.add_argument("--max-tokens", type=int, default=4096, help="最大token数")
    
    args = parser.parse_args()
    
    result = {}
    
    if args.list_providers:
        result = list_providers()
    elif args.check_provider:
        result = check_provider_status(args.check_provider)
    elif args.call:
        if not args.provider:
            result = {"error": "--call 需要指定 --provider 参数"}
        elif not args.prompt:
            result = {"error": "--call 需要指定 --prompt 参数"}
        else:
            result = call_llm(
                provider=args.provider,
                prompt=args.prompt,
                model=args.model,
                temperature=args.temperature,
                max_tokens=args.max_tokens
            )
    elif args.chat:
        if not args.provider:
            result = {"error": "--chat 需要指定 --provider 参数"}
        elif not args.messages:
            result = {"error": "--chat 需要指定 --messages 参数"}
        else:
            try:
                messages = json.loads(args.messages)
                result = chat(
                    provider=args.provider,
                    messages=messages,
                    model=args.model,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens
                )
            except json.JSONDecodeError:
                result = {"error": "messages 参数格式错误，应为有效的JSON数组"}
    
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
