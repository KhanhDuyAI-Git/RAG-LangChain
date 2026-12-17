# RAG Clinic — Trợ lý nha khoa tiếng Việt (bản tóm tắt)

> Tài liệu đầy đủ bằng tiếng Anh: [README.md](README.md).
> Toàn bộ dữ liệu phòng khám (bệnh nhân, lịch hẹn, dịch vụ, bác sĩ) và
> system prompt đều là **dữ liệu giả lập / tiếng Việt**.

## Dự án là gì

Chatbot lễ tân nha khoa chạy trên FastAPI + LangChain: agent gọi tool
(SQL SQLite cho giá/lịch hẹn + Chroma cho tài liệu chính sách), phân
quyền khách/lễ tân qua `X-Token`, booking luôn ở trạng thái `pending`
chờ lễ tân confirm, session memory trên Redis, UI chat kèm **sơ đồ
luồng dữ liệu realtime** qua SSE tại `/chat`, và bộ đánh giá RAGAS.

## Chạy nhanh

```bash
python -m venv venv && venv\Scripts\activate   # Windows
pip install -r requirements.txt && pip install -e .
copy .env.example .env                          # điền key thật

python data/public/sql/init_services.py
python data/public/sql/init_doctors.py
python data/public/sql/init_appointments.py
python scripts/build_service_index.py

uvicorn api.app:app --reload   # → http://localhost:8000/chat
```

Cần: Python 3.11+, Redis, Ollama (`bge-m3`), OpenAI API key, Cohere API
key (cho reranker). Chi tiết biến môi trường, eval RAGAS và giới hạn
đã biết xem [README.md](README.md).
