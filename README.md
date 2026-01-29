# Narrative Stress Test Engine

> **Gerçek LLM çıktıları üzerinden politik metin analizi**

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 📋 Overview

**Narrative Stress Test Engine**, politik metinlerin farklı okur rollerinde yarattığı anlatısal gerilimleri (narrative fractures) tespit etmek için tasarlanmış, çok ajanlı bir LLM tabanlı analiz sistemidir.

Bu sistem:
- ✅ Zincirleme düşünce (chain-of-thought) kullanmaz
- ✅ Yorum, öneri veya yeniden yazım yapmaz  
- ✅ Sadece **yapısal gözlem** üretir
- ✅ Stub, placeholder veya boş çıktı içermez

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    STRESS TEST PIPELINE                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  Input Text                                                     │
│      ↓                                                          │
│  ┌─────────────────┐                                            │
│  │ ShortTermMemory │  ← Ephemeral, run-scoped                   │
│  └────────┬────────┘                                            │
│           ↓                                                     │
│  ┌──────────────────────────────────────┐                       │
│  │     NarrativeAgent (4 Roller)        │  ← LLM-powered       │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ │                       │
│  │  │opposition│ │supporter│ │undecided│ │                       │
│  │  │_reader   │ │_reader  │ │_voter   │ │                       │
│  │  └─────────┘ └─────────┘ └─────────┘ │                       │
│  │  ┌─────────┐                          │                       │
│  │  │media_   │                          │                       │
│  │  │editor   │                          │                       │
│  │  └─────────┘                          │                       │
│  └────────┬──────────────────────────────┘                       │
│           ↓                                                     │
│  ┌─────────────────┐  ← Schema-only communication               │
│  │  FractureAgent  │  ← Cross-role fracture detection          │
│  └────────┬────────┘                                            │
│           ↓                                                     │
│  ┌─────────────────┐  ← Synthesis & reporting                   │
│  │ ModeratorAgent  │                                            │
│  └────────┬────────┘                                            │
│           ↓                                                     │
│  ┌─────────────────┐                                            │
│  │  StressReport   │  ← JSON output                             │
│  └─────────────────┘                                            │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com/) (local LLM server)
- `qwen2.5:7b-instruct` model

### Installation

```bash
# Clone repository
git clone <repository-url>
cd narrative_stress_test_engine

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# .venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env file with your settings

# Start Ollama server
ollama serve

# Pull required model (in another terminal)
ollama pull qwen2.5:7b-instruct
```

### Usage

```bash
# Run stress test with sample text
python main.py
```

**Example Output:**
```json
{
  "grouped_fractures": [
    {
      "group_name": "Güvenilirlik Sorunları",
      "fracture_type": "credibility",
      "fractures": [
        {"text_span": "yargıya güven", "severity": "high"}
      ],
      "count": 1
    }
  ],
  "summary": "Metin, 2 adet yüksek şiddetli anlatı kırılganlığı içeriyor...",
  "debug_info": {
    "number_of_roles": 4,
    "total_pressure_points": 12,
    "detected_fracture_count": 3
  }
}
```

## 📁 Project Structure

```
narrative_stress_test_engine/
├── main.py                          # Entry point & orchestration
├── requirements.txt                 # Python dependencies
├── README.md                        # Project documentation
├── .env                             # Environment variables (gitignored)
├── .env.example                     # Environment template
├── .gitignore                       # Git ignore rules
├── test_input.txt                   # Sample political text (full)
├── test_input_short.txt             # Sample political text (short)
│
└── narrative_stress_test/           # Main package
    ├── __init__.py
    ├── llm_client.py               # Ollama API client
    │
    ├── agents/                     # Agent implementations
    │   ├── __init__.py
    │   ├── base.py                 # Abstract base agent
    │   ├── narrative_agent.py      # Role-based text analysis
    │   ├── fracture_agent.py       # Cross-role fracture detection
    │   └── moderator_agent.py      # Report synthesis
    │
    ├── prompts/                    # LLM prompts (Turkish)
    │   ├── __init__.py
    │   ├── narrative.py            # NarrativeAgent prompts
    │   ├── fracture.py             # FractureAgent prompts
    │   └── moderator.py            # ModeratorAgent prompts
    │
    ├── schemas/                    # Data models
    │   ├── __init__.py
    │   ├── narrative.py            # NarrativeAnalysis dataclass
    │   ├── fracture.py             # FractureAnalysis dataclass
    │   └── moderator.py            # StressReport dataclass
    │
    ├── memory/                     # Memory management
    │   ├── __init__.py
    │   ├── short_term.py           # Ephemeral run memory
    │   └── long_term.py            # Pattern storage (read-only)
    │
    └── docs/
        ├── __init__.py
        └── architecture.md         # Detailed architecture (TR)
```

## 🔧 Core Components

### 1. NarrativeAgent

Metni belirli bir okur rolünden analiz eder.

**Supported Roles:**
- `opposition_reader` - Muhalefet perspektifi
- `supporter_reader` - Destekçi perspektifi
- `undecided_voter` - Kararsız seçmen perspektifi
- `media_editor` - Medya editörü perspektifi

**Output Schema:**
```python
@dataclass
class NarrativeAnalysis:
    role: str
    detected_themes: List[str]              # Min 3 items
    narrative_pressure_points: List[str]    # Min 3 items
```

### 2. FractureAgent

Farklı rollerin çıktılarındaki örtüşen ama farklı baskı noktalarını tespit eder.

**Fracture Types:**
- `ambiguity` - Belirsizlik ve tutarsızlık
- `credibility` - Güvenilirlik sorunları
- `tone_misalignment` - Ton uyumsuzluğu
- `exclusion` - Dışlayıcı anlatı

**Output Schema:**
```python
@dataclass
class FractureAnalysis:
    fracture_points: List[FracturePoint]
    severity: str                           # medium | high
    role_conflicts: List[str]
```

### 3. ModeratorAgent

Fracture sonuçlarını normalize edip okunabilir tek bir rapora dönüştürür.

**Output Schema:**
```python
@dataclass
class StressReport:
    grouped_fractures: List[dict]
    summary: str                            # 2-3 cümle, somut
    debug_info: dict
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file from `.env.example`:

```bash
cp .env.example .env
```

**Available Variables:**

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama API endpoint |
| `OLLAMA_MODEL` | `qwen2.5:7b-instruct` | Model name |
| `TEMPERATURE` | `0.3` | Sampling temperature (0.0-1.0) |
| `TOP_P` | `0.9` | Nucleus sampling parameter |
| `TIMEOUT` | `300` | Request timeout in seconds |

### LLM Parameters

```python
# narrative_stress_test/llm_client.py
OllamaClient(
    model="qwen2.5:7b-instruct",
    base_url="http://localhost:11434",
    temperature=0.3,      # Düşük yaratıcılık, yüksek determinizm
    top_p=0.9,
    timeout=300,          # 5 dakika
)
```

### Memory Rules

**ShortTermMemory:**
- Run bazlı, ephemeral
- Input text + agent çıktıları saklanır
- Run sonunda otomatik destroy edilir

**LongTermMemory:**
- Raw text saklanmaz
- Sadece soyut fracture pattern'ları
- Execution sırasında read-only

## 📝 Design Principles

| Principle | Description |
|-----------|-------------|
| **LLM-first** | Tüm analizler gerçek LLM çağrılarıyla yapılır |
| **Schema-only** | Agent'lar arası iletişim sadece schema objeleriyle olur |
| **Deterministic** | Agent'lar sıralı çalışır |
| **Fail-fast** | Geçersiz veya boş çıktı exception üretir |
| **No CoT** | Chain-of-thought kullanılmaz |
| **No Adaptation** | Agent davranışı değiştirilemez |

## 🧪 Testing

```bash
# Run with short sample
python main.py

# Expected behavior:
# - 4 role-based analyses (stderr output)
# - Fracture detection (stderr output)
# - JSON report (stdout)
```

## 🛡️ Error Handling

- **Parse Error:** Max 2 retry, sonra `RuntimeError`
- **Empty Output:** `RuntimeError`
- **Insufficient Items:** `ValueError`
- **LLM Timeout:** `RuntimeError`

## 📚 Documentation

- [Architecture Details](narrative_stress_test/docs/architecture.md) (Türkçe)

## 🤝 Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## 📄 License

MIT License - see [LICENSE](LICENSE) file for details.

---

> *"Boş çalışıyorsa, çalışmıyordur."*
>
> Bu mimari **vibe coding için değil**, **gerçek çıktı görmek için** tasarlanmıştır.
