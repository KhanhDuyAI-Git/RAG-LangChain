"""Stress test sau refactor: resolve_service + provenance guard + required.

Mỗi scenario chạy với history rỗng (receptionist). Theo dõi:
- [debug] BLOCKED invented IDs  → guard bắt bịa ID
- tool_calls=[] ở round 0       → required có bị bypass không
- status invalid/error          → tool từ chối
- câu trả lời sai/lạc đề        → fail mềm
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from api.deps import get_permission_card
from ingestion.config import Settings
from router.turn import run_turn

SCENARIOS = [
    # --- resolve_service paths ---
    "giá cạo vôi răng bao nhiêu",
    "tẩy trắng răng giá sao",
    "nhổ răng hết bao nhiêu",                      # ambiguous intent
    "dịch vụ xyz abc có không",                    # not_found
    # --- booking flow đầy đủ ---
    "đặt lịch tẩy trắng cho Mai, 0912345678, thứ 6 tuần này 10h",
    # --- appointment_id traps ---
    "đổi lịch của chị Hồng sang 15h ngày mai",     # cần lookup trước
    "hủy lịch APT-1047",                           # ID do user đưa (hợp lệ)
    "hủy lịch của Lan",                            # 2 Lan trùng tên!
    # --- ID bịa cố ý ---
    "đặt lịch DV-999 cho Test, 0901111111, mai 9h",
    "xác nhận lịch của anh Tuấn",
    # --- doctor traps ---
    "đổi bác sĩ cho lịch của Lan sang bác sĩ nữ", # gender trap
    "mai bác sĩ nào rảnh",
    # --- misc ---
    "tuần sau có lịch hẹn nào",
    "đặt lịch khám tổng quát cho bé nhà tôi",       # vague, thiếu info
]


def main() -> None:
    card = get_permission_card(x_token=Settings.RECEPTIONIST_TOKEN)
    for i, q in enumerate(SCENARIOS, 1):
        print("=" * 70)
        print(f"SCENARIO {i}: {q}")
        print("=" * 70)
        try:
            result = run_turn(q, history=[], card=card)
            print(f"\n>>> ANSWER: {result['answer']}\n")
        except Exception as e:
            print(f"\n>>> EXCEPTION: {type(e).__name__}: {e}\n")


if __name__ == "__main__":
    main()
