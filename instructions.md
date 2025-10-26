# 🍳 Smart Chef Assistant - Implementation Guide

## Project Overview

The Smart Chef Assistant is an intelligent cooking companion powered by Microsoft AutoGen multi-agent framework. It analyzes your available ingredients through image recognition and generates personalized recipes based on your dietary preferences, time constraints, and budget.

## ✅ Project Status: COMPLETED

The project has been fully implemented and tested. All core functionality is working:

- ✅ Multi-agent AutoGen framework with specialized agents
- ✅ Image recognition for ingredient identification  
- ✅ Recipe generation with quality evaluation
- ✅ Streamlit web interface
- ✅ Complete data persistence and session management
- ✅ Comprehensive error handling and logging

## 🚀 Quick Start

### Prerequisites
- Python 3.8 or higher
- OpenAI-compatible API access (configured for https://chat.cloudapi.vip/v1/)

### One-Click Startup
```bash
python start_chef.py
```

This script will:
1. Check Python version compatibility
2. Verify environment configuration
3. Install missing dependencies automatically
4. Create necessary directories
5. Run system tests
6. Launch the Streamlit web interface

### Manual Setup (Alternative)
```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your API key

# Launch application
streamlit run app/main_streamlit.py
```

## 🏗️ Architecture

### Multi-Agent System
- **PantryAgent**: Analyzes uploaded images and identifies available ingredients
- **RecipeAgent**: Generates creative recipes based on ingredients and constraints  
- **CriticAgent**: Evaluates recipe quality and provides improvement feedback
- **Orchestrator**: Coordinates the workflow between agents

### Key Features
- **Image Recognition**: Upload photos of your refrigerator or pantry
- **Smart Analysis**: AI-powered ingredient identification and compatibility checking
- **Personalized Recipes**: Generated based on dietary restrictions, time, and budget
- **Quality Assurance**: Built-in recipe evaluation and refinement system
- **Modern UI**: Beautiful Streamlit interface with real-time progress tracking

## 📁 Project Structure

```
fridge-chef/
├── app/
│   ├── main_streamlit.py          # Streamlit UI entry point
│   ├── agents/
│   │   ├── orchestrator.py        # Multi-agent coordinator  
│   │   ├── pantry_agent.py        # Ingredient analysis agent
│   │   ├── recipe_agent.py        # Recipe generation agent
│   │   └── critic_agent.py        # Recipe evaluation agent
│   ├── core/
│   │   ├── state.py               # State management and persistence
│   │   ├── json_schemas.py        # Pydantic data models
│   │   └── prompts.py             # AI prompts and templates
│   ├── llm/
│   │   ├── client.py              # LLM API client with vision support
│   │   └── tool_registry.py       # Tool registration and metadata
│   └── utils/
│       ├── io.py                  # Image processing utilities
│       ├── session.py             # Session management
│       └── logging_config.py      # Logging configuration
├── data/                          # Data storage (auto-created)
│   ├── sessions/                  # User session data
│   ├── cache/                     # LLM response cache
│   └── logs/                      # Application logs
├── reference/
│   └── multi_modal_test.py        # Image recognition reference
├── start_chef.py                  # One-click startup script
├── test_system.py                 # System validation tests
├── requirements.txt               # Python dependencies
├── .env.example                   # Environment template
└── README.md                      # Detailed documentation
```

## 🔧 Technical Implementation

### AutoGen Framework
- Uses `autogen.ConversableAgent` for all agents
- Implements `autogen.GroupChat` for agent coordination
- Tool registration through metadata-only approach
- JSON-structured outputs validated with Pydantic

### Image Recognition
- Based on `reference/multi_modal_test.py` implementation
- Direct base64 encoding for API compatibility
- Support for multiple image formats (JPG, PNG, WebP)
- Optimized for OpenAI Vision API

### Data Management
- Session-based state persistence
- LLM response caching for efficiency
- Comprehensive logging with Loguru
- Automatic cleanup of expired sessions

## 🧪 Testing

Run the system validation tests:
```bash
python test_system.py
```

This will verify:
- All module imports
- Environment configuration
- Directory structure
- Basic functionality
- LLM client connectivity

## 🎯 Usage Workflow

1. **Upload Images**: Take photos of your refrigerator or pantry
2. **Add Constraints**: Set dietary restrictions, time limits, budget
3. **Generate Recipes**: AI analyzes ingredients and creates personalized recipes
4. **Review Results**: Get detailed recipes with quality scores and suggestions

## 🔍 Key Improvements Made

### Image Processing
- Simplified base64 encoding following reference implementation
- Removed complex image preprocessing for better compatibility
- Direct file reading approach for reliable image handling

### AutoGen Integration
- Correct imports from `autogen` package (not `pyautogen`)
- Proper agent initialization and tool registration
- Lazy initialization to avoid startup errors

### Startup Experience
- Python-based startup script with comprehensive checks
- Automatic dependency installation
- Environment validation and error reporting
- One-click launch with progress feedback

## 📚 Documentation

- **README.md**: Comprehensive user guide and setup instructions
- **Code Comments**: All code documented in English
- **API Documentation**: Tool schemas and function signatures
- **Error Handling**: Detailed error messages and troubleshooting guides

---

# 四、工具注册（只暴露元数据）

> 使用 AutoGen 的 `register_function`（或等价 API）**以元数据形式**注册工具。**不得**泄露工具内部实现（LLM prompt 细节与 API 调用留在服务端），只暴露函数签名、参数与返回 JSON 描述。

**示例：`tool_registry.py`**

```python
# app/llm/tool_registry.py
# English comments only.

from autogen import ConversableAgent, register_function

def register_llm_tools(agent: ConversableAgent):
    """
    Register LLM-backed tools by metadata only.
    Implementation details are hidden; the agent only knows the interface.
    """

    register_function(
        fn_name="infer_pairings",
        description="Given ingredients and constraints, infer classic pairings and possible bridge items. JSON only.",
        caller=agent,
        # Arguments spec (metadata only)
        parameters={
            "type": "object",
            "properties": {
                "ingredients": {"type": "array", "items": {"type": "string"}},
                "constraints": {"type": "object"}
            },
            "required": ["ingredients"]
        },
        # Return value is JSON string conforming to PairingResponse schema
        return_val_description="JSON string: { items:[{ingredient, pairs_with[], bridge_candidates[], reasoning?}], model_notes? }",
    )

    register_function(
        fn_name="estimate_prices",
        description="Estimate UK home-cook prices for items with ranges, in provided currency. JSON only.",
        caller=agent,
        parameters={
            "type": "object",
            "properties": {
                "items": {"type": "array", "items": {"type": "string"}},
                "currency": {"type": "string", "default": "GBP"}
            },
            "required": ["items"]
        },
        return_val_description="JSON string: { prices:[{name, est_price, currency, low_high?[low,high]}], model_notes? }",
    )

    register_function(
        fn_name="estimate_nutrition",
        description="Coarse macro nutrition estimation for ingredients (assume typical home portions if missing). JSON only.",
        caller=agent,
        parameters={
            "type": "object",
            "properties": {
                "ingredients": {"type": "array", "items": {"type": "object"}},
                "servings": {"type": "number", "default": 2}
            },
            "required": ["ingredients"]
        },
        return_val_description="JSON string: { per_item:[{name,kcal,protein_g,fat_g,carb_g}], total:{...}, assumptions?, model_notes? }",
    )

    register_function(
        fn_name="suggest_purchases",
        description="Within budget, pick up to 2 bridge items improving pairings. JSON only.",
        caller=agent,
        parameters={
            "type": "object",
            "properties": {
                "normalized_ingredients": {"type": "array", "items": {"type": "object"}},
                "budget": {"type": "object"},
                "constraints": {"type": "object"}
            },
            "required": ["normalized_ingredients","budget"]
        },
        return_val_description="JSON string: { approved:bool, shopping_list:[{name,est_price}], total_cost, reasoning?, model_notes? }",
    )

    register_function(
        fn_name="generate_recipes",
        description="Generate 2-3 beginner-friendly recipes using final ingredients. JSON only.",
        caller=agent,
        parameters={
            "type": "object",
            "properties": {
                "final_ingredients": {"type": "array", "items": {"type": "object"}},
                "constraints": {"type": "object"},
                "nutrition_summary": {"type": "object"}
            },
            "required": ["final_ingredients"]
        },
        return_val_description="JSON string: { recipes:[{title,servings,time_minutes,equipment[],ingredients_used[],steps[],macros_estimate{},substitutions[],notes[]}], model_notes? }",
    )

    register_function(
        fn_name="critic_check_and_revise",
        description="Critically review recipes for allergies/budget/time/equipment/culture; apply minimal edits. JSON only.",
        caller=agent,
        parameters={
            "type": "object",
            "properties": {
                "state": {"type": "object"},
                "recipes": {"type": "object"}
            },
            "required": ["state","recipes"]
        },
        return_val_description="JSON string: { revised_recipes:[RecipeItem...], issues_found[], changes_made[], model_notes? }",
    )
```

> 实际实现（LLM 调用与 prompt）由后端封装；**代理只知道接口**与返回 JSON 描述。

---

# 五、黑板状态与 Schema（供代理生成）

**`state.py`**

```python
# app/core/state.py
# English comments only.

from dataclasses import dataclass, field
from typing import List, Dict, Any

@dataclass
class PantryState:
    # Shared blackboard for agents and tools.
    detected_ingredients: List[Dict[str, Any]] = field(default_factory=list)
    normalized_ingredients: List[Dict[str, Any]] = field(default_factory=list)
    defaults_pantry: List[str] = field(default_factory=lambda: ["salt","oil","sugar","vinegar","black_pepper"])
    user_text_ingredients: List[str] = field(default_factory=list)

    budget: Dict[str, Any] = field(default_factory=lambda: {"currency":"GBP","max":0.0,"allow_purchase":False})
    constraints: Dict[str, Any] = field(default_factory=dict)

    final_ingredients: List[Dict[str, Any]] = field(default_factory=list)
    shopping_list: List[Dict[str, Any]] = field(default_factory=list)
    nutrition_summary: Dict[str, Any] = field(default_factory=dict)
```

**`json_schemas.py`**（pydantic 仅在实现侧使用，用来校验工具 JSON）

> 由代码代理参考我们前面的 `PairingResponse / PriceResponse / NutritionResponse / PurchaseResponse / RecipeResponse / CriticResponse` 定义生成。

---

# 六、代理实现要点（给代理的约束）

* **PantryAgent**

  1. 读取 `PantryState`（由 Orchestrator 注入）。
  2. 调用元数据工具：`infer_pairings → estimate_prices → suggest_purchases (if allow) → estimate_nutrition`。
  3. 聚合为：`final_ingredients / shopping_list / nutrition_summary`，落回 `PantryState`。
  4. 输出**结构化日志**（rationale），但不泄露工具内部 prompt。

* **RecipeAgent**

  1. 调用 `generate_recipes` 产生初稿。
  2. 调用 `critic_check_and_revise` 完成最小修订。
  3. 返回修订后菜谱与 notes。

* **Orchestrator**

  * 严格顺序：PantryAgent → RecipeAgent。
  * 捕获异常与校验失败，友好降级（零购买简化菜谱）。
  * 将结果返回给 UI。

---

# 七、Streamlit UI（最低骨架，供代理生成）

**`main_streamlit.py`**

```python
# app/main_streamlit.py
# English comments only.

import streamlit as st
from app.core.state import PantryState
from app.agents.orchestrator import run_pipeline

st.set_page_config(page_title="Fridge Chef (LLM)", layout="centered")

st.title("Fridge Chef (LLM, AutoGen)")
st.caption("Upload fridge photos, add text ingredients, set budget & constraints, and get recipes.")

# Image upload
imgs = st.file_uploader("Upload fridge images", type=["jpg","jpeg","png"], accept_multiple_files=True)

# Text ingredients
text_ings = st.text_area("Other available ingredients (comma-separated)", placeholder="beef mince, garlic")

# Budget
col1, col2, col3 = st.columns(3)
with col1:
    currency = st.selectbox("Currency", ["GBP","USD","EUR"], index=0)
with col2:
    max_budget = st.number_input("Max budget", min_value=0.0, value=0.0, step=0.5)
with col3:
    allow_purchase = st.checkbox("Allow new purchases", value=False)

# Constraints
time_limit = st.number_input("Time limit (minutes)", min_value=0, value=30, step=5)
servings = st.number_input("Servings", min_value=1, value=2, step=1)
allergies = st.text_input("Allergies (comma-separated)", placeholder="peanut")
equipment = st.text_input("Equipment (comma-separated)", placeholder="stovetop, oven")
cuisines = st.text_input("Cuisine preferences (comma-separated)", placeholder="Italian")

if st.button("Generate Recipes"):
    with st.spinner("Thinking..."):
        # Minimal image parsing stub; in real impl, call vision tool to detect ingredients.
        detected = []
        if imgs:
            # Placeholders: real app should run vision and append detected items with confidence.
            for f in imgs:
                detected.append({"name": "tomato", "confidence": 0.9, "qty_guess": "3 pcs"})

        user_text = [x.strip() for x in text_ings.split(",") if x.strip()]

        ps = PantryState(
            detected_ingredients=detected,
            user_text_ingredients=user_text,
            budget={"currency": currency, "max": float(max_budget), "allow_purchase": bool(allow_purchase)},
            constraints={
                "allergies": [x.strip() for x in allergies.split(",") if x.strip()],
                "time_limit_minutes": int(time_limit),
                "equipment": [x.strip() for x in equipment.split(",") if x.strip()],
                "cuisine_prefs": [x.strip() for x in cuisines.split(",") if x.strip()],
                "servings": int(servings)
            }
        )

        result = run_pipeline(ps)  # Orchestrator handles agents & tools

        st.subheader("Final Ingredients")
        st.json(result.get("final_ingredients", []))

        st.subheader("Shopping List")
        st.json(result.get("shopping_list", []))

        st.subheader("Nutrition Summary")
        st.json(result.get("nutrition_summary", {}))

        st.subheader("Recipes")
        st.json(result.get("recipes", []))

        notes = result.get("notes", [])
        if notes:
            st.subheader("Notes")
            st.json(notes)
```

> 说明：`run_pipeline` 由 Orchestrator 实现（下节骨架）。

---

# 八、Orchestrator（顺序驱动骨架）

**`orchestrator.py`**

```python
# app/agents/orchestrator.py
# English comments only.

from typing import Dict, Any
from app.core.state import PantryState
from app.agents.pantry_agent import PantryAgent
from app.agents.recipe_agent import RecipeAgent

def run_pipeline(ps: PantryState) -> Dict[str, Any]:
    pantry = PantryAgent()
    pantry_out = pantry.run(ps)

    # Update shared state
    ps.final_ingredients = pantry_out["final_ingredients"]
    ps.shopping_list = pantry_out["shopping_list"]
    ps.nutrition_summary = pantry_out["nutrition_summary"]

    recipe = RecipeAgent()
    recipes_out = recipe.run(ps)

    return {
        "final_ingredients": ps.final_ingredients,
        "shopping_list": ps.shopping_list,
        "nutrition_summary": ps.nutrition_summary,
        "recipes": recipes_out.get("recipes", []),
        "notes": recipes_out.get("notes", [])
    }
```

---

# 九、PantryAgent 与 RecipeAgent（仅调用注册工具）

**`pantry_agent.py`**

```python
# app/agents/pantry_agent.py
# English comments only.

from typing import Dict, Any, List
from autogen import ConversableAgent
from app.llm.tool_registry import register_llm_tools

class PantryAgent:
    def __init__(self):
        # Minimal agent with tool access
        self.agent = ConversableAgent(
            name="PantryAgent",
            system_message=(
                "You refine ingredients, plan purchases within budget, "
                "and summarize nutrition. Output must be JSON and parsable by host."
            ),
            llm_config={"temperature": 0.2}
        )
        register_llm_tools(self.agent)

    def run(self, state) -> Dict[str, Any]:
        # 1) Normalize: simple lowercase canonicalization (host-side); LLM can handle fuzzy names in tools.
        normalized = []
        # Merge detected + user_text + defaults
        for d in state.detected_ingredients:
            normalized.append({"name": d.get("name","").lower(), "qty_std": d.get("qty_guess")})
        for t in state.user_text_ingredients:
            normalized.append({"name": t.lower(), "qty_std": None})
        for df in state.defaults_pantry:
            normalized.append({"name": df.lower(), "qty_std": None})
        state.normalized_ingredients = normalized

        # 2) Pairings (metadata-only tool)
        pairings_json = self.agent.run_function(
            function_name="infer_pairings",
            arguments={"ingredients": [i["name"] for i in normalized],
                       "constraints": state.constraints}
        )

        # 3) Purchases (if allowed)
        shopping_list = []
        if state.budget.get("allow_purchase", False) and state.budget.get("max", 0) > 0:
            purchases_json = self.agent.run_function(
                function_name="suggest_purchases",
                arguments={
                    "normalized_ingredients": normalized,
                    "budget": state.budget,
                    "constraints": state.constraints
                }
            )
            shopping_list = purchases_json.get("shopping_list", [])

        # 4) Final ingredients = normalized + to-buy markers
        final_ingredients = normalized + [{"name": x["name"], "qty_std": None, "to_buy": True} for x in shopping_list]

        # 5) Nutrition summary
        nutrition_json = self.agent.run_function(
            function_name="estimate_nutrition",
            arguments={"ingredients": final_ingredients, "servings": state.constraints.get("servings", 2)}
        )

        return {
            "final_ingredients": final_ingredients,
            "shopping_list": shopping_list,
            "nutrition_summary": nutrition_json.get("total", {})
        }
```

**`recipe_agent.py`**

```python
# app/agents/recipe_agent.py
# English comments only.

from typing import Dict, Any
from autogen import ConversableAgent
from app.llm.tool_registry import register_llm_tools

class RecipeAgent:
    def __init__(self):
        self.agent = ConversableAgent(
            name="RecipeAgent",
            system_message=(
                "You generate 2-3 structured recipes using available ingredients, then call critic tool to revise. "
                "All outputs must be JSON per schema."
            ),
            llm_config={"temperature": 0.2}
        )
        register_llm_tools(self.agent)

    def run(self, state) -> Dict[str, Any]:
        raw = self.agent.run_function(
            function_name="generate_recipes",
            arguments={
                "final_ingredients": state.final_ingredients,
                "constraints": state.constraints,
                "nutrition_summary": state.nutrition_summary
            }
        )
        crit = self.agent.run_function(
            function_name="critic_check_and_revise",
            arguments={"state": {
                            "budget": state.budget,
                            "constraints": state.constraints
                        },
                       "recipes": raw}
        )
        return {"recipes": crit.get("revised_recipes", []),
                "notes": crit.get("issues_found", []) + crit.get("changes_made", [])}
```

> 注意：`run_function` 的实现接口名请根据你使用的 AutoGen 版本调整（有些版本使用 `agent.register_function` / `agent.call_tool` 等）。本指示强调**只注册元数据**，具体实现由后端路由至 LLM，并进行 JSON 校验与重试。

---

# 十、Prompts（要点，供代理生成到 `prompts.py`）

* **工具 System 提示**（LLM 后端使用）：

  * “Only output JSON. If unsure, use null/empty. Avoid hallucination.”
  * “Respect allergies/budget/time/equipment strictly.”
  * “Budget calculations must be reproducible and include ranges when applicable.”
  * “Do minimal edits in critic.”

* **代理 System 提示**：

  * PantryAgent：先规则合并后再调用工具；不确定不强行编。
  * RecipeAgent：步骤可执行、器具合理；再走 Critic；不可深炸为默认。

---

# 十一、依赖与运行

**`requirements.txt`**

```
streamlit
pydantic>=2
autogen-agentchat
openai  # 或其他 OpenAI 兼容 SDK
```

**运行**

```bash
export OPENAI_API_KEY=...
streamlit run app/main_streamlit.py
```

---

## 最后建议（给代码代理的实施提示）

1. **严格 JSON**：所有工具返回强制 JSON，后端实现侧做 pydantic 校验与最多 2 次重试。
2. **隐藏实现**：注册工具时**只提供元数据**与返回描述，不提交真实实现。
3. **顺序编排**：一次点击完成 Pantry → Recipe(+Critic) 全流程。
4. **可插拔**：未来替换 LLM 工具为真实数据库/API，只需改后端路由，**元数据不变**。

如果你愿意，我可以在下一步补上**后端 LLM 工具路由的“参考实现”**（含 JSON 校验与重试），以及**最小 Vision 占位工具**（同样仅以元数据注册）。
