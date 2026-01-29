Tamam, netleştirelim 👍
Aşağıda **LLM gerçekten çıktı üretecek şekilde güncellenmiş `architecture.md` içeriğini** veriyorum.
Bunu **birebir**
`/home/baran/Desktop/narrative_stress_test_engine/narrative_stress_test/docs/architecture.md`
dosyasına koyup **Kilo Code’a okutacaksın**.

Bu doküman şunu garanti eder:
👉 *“Stub yok, boş schema yok, LLM çağrısı zorunlu, MVP çıktı var.”*

---

# Narrative Stress Test Engine – Architecture (LLM-Driven MVP)

## 1. Amaç (Purpose)

Narrative Stress Test Engine, politik metinlerin **farklı okur rollerinde** yarattığı anlatısal gerilimleri (narrative fractures) **gerçek LLM çıktıları** üzerinden tespit etmek için tasarlanmıştır.

Bu sistem:

* Zincirleme düşünce (chain-of-thought) kullanmaz
* Yorum, öneri veya yeniden yazım yapmaz
* Sadece **yapısal gözlem** üretir

⚠️ **Stub, placeholder veya boş çıktı MVP’de yasaktır.**

---

## 2. Temel Prensipler

* **LLM-first**: Tüm analizler gerçek LLM çağrılarıyla yapılır
* **Schema-only communication**: Agent’lar arası iletişim sadece schema objeleriyle olur
* **Deterministic orchestration**: Agent’lar sıralı çalışır
* **Fail-fast**: Geçersiz veya boş çıktı exception üretir

---

## 3. Model Katmanı

### 3.1 Model Seçimi

* Provider: **Ollama (local)**
* Model: **qwen2.5:7b-instruct**
* Dil: **Türkçe**
* Temperature: `0.3`
* Top-p: `0.9`
* Timeout: `120s`
* Streaming: `false`

LLM erişimi **sadece NarrativeAgent ve FractureAgent** içindedir.

---

## 4. Agent Mimarisi

### 4.1 NarrativeAgent

**Amaç:**
Metni belirli bir okur rolünden analiz etmek.

**Roller (sabit):**

* `opposition_reader`
* `supporter_reader`
* `undecided_voter`
* `media_editor`

**Zorunlu Kurallar:**

* Her role için **gerçek LLM çağrısı**
* En az:

  * 3 `detected_themes`
  * 3 `narrative_pressure_points`
* Eğer açıkça yoksa:

  > Ton, tekrar, vurgu ve duygusal yükten **örtük (latent)** temalar çıkar
* Boş liste DÖNEMEZ
* Gerekçe, açıklama, meta YASAK

**Çıktı Schema: `NarrativeAnalysis`**

```python
role: str
detected_themes: List[str]
narrative_pressure_points: List[str]
```

**Geçersiz çıktı davranışı:**

* LLM çıktısı parse edilemezse: retry (max 2)
* Hâlâ geçersizse: `RuntimeError`

---

### 4.2 FractureAgent

**Amaç:**
Farklı rollerin çıktılarındaki **örtüşen ama farklı baskı noktalarını** tespit etmek.

**Fracture Tanımı:**
Bir fracture vardır eğer:

* Aynı tema ≥ 2 rolde görülüyorsa
* AMA baskı noktaları:

  * suçlama yönü
  * duygusal ağırlık
  * çerçeveleme
    açısından farklıysa

**Zorunlu Kurallar:**

* En az **1 fracture üretmek zorunda**
* `severity` minimum **medium**
* Raw text ASLA görmez
* Sadece `NarrativeAnalysis` alır

**Çıktı Schema: `FractureAnalysis`**

```python
fracture_points: List[FracturePoint]
severity: str
role_conflicts: List[str]
```

---

### 4.3 ModeratorAgent

**Amaç:**
Fracture sonuçlarını normalize edip **okunabilir tek bir rapora** dönüştürmek.

**Kurallar:**

* Yeni içgörü YASAK
* Yorum YASAK
* Sadece gruplama ve özetleme
* `grouped_fractures` BOŞ OLAMAZ

**Çıktı Schema: `StressReport`**

```python
grouped_fractures: List[dict]
summary: str
debug_info: dict
```

**Summary kuralları:**

* 2–3 cümle
* Somut
* Politik bağlamlı
* “Genel”, “muğlak” ifadeler YASAK

---

## 5. Memory Mimarisi

### 5.1 ShortTermMemory

* Run bazlıdır
* Input text + agent çıktıları saklanır
* Run sonunda **destroy edilir**
* Persistence YOK

---

### 5.2 LongTermMemory (Sadece Etiketleme)

* Raw text YASAK
* Full output YASAK
* Sadece **soyut fracture pattern’ları**
* Execution sırasında **read-only**

Agent davranışı ASLA değiştirilemez.

---

## 6. Orkestrasyon Akışı

```
Input Text
   ↓
ShortTermMemory (ephemeral)
   ↓
NarrativeAgent (4 rol, LLM)
   ↓
FractureAgent (LLM-assisted reasoning)
   ↓
ModeratorAgent
   ↓
StressReport (stdout)
```

---

## 7. MVP Başarı Kriterleri

`python main.py` çalıştığında:

✅ En az 1 fracture
✅ grouped_fractures dolu
✅ summary anlamlı
✅ LLM çağrısı yapılmış
❌ Stub yok
❌ Boş liste yok

Başarısız durumda:

* Sistem sessiz kalmaz
* Exception üretir

---

## 8. Bilinçli Olarak Yapılmayanlar

* Chain-of-thought
* Agent memory learning
* Otomatik pattern promotion
* Davranış adaptasyonu

---

## 9. Son Not

Bu mimari **vibe coding için değil**,
**gerçek çıktı görmek için** tasarlanmıştır.

> “Boş çalışıyorsa, çalışmıyordur.”

---
