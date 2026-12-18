"""Generate synthetic Vietnamese clinic PDFs for the public corpus.

The project ships only synthetic data, so these documents are written
here (not hand-made) to grow the retrieval corpus for evaluation.
Requires reportlab + a Unicode TTF (arial.ttf on Windows).

Run:  python scripts/generate_sample_pdfs.py
Output: data/public/exports/*.pdf  (gitignored — local artifacts)
"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "public" / "exports"

FONT_DIR = Path(r"C:\Windows\Fonts")
pdfmetrics.registerFont(TTFont("VN", str(FONT_DIR / "arial.ttf")))
pdfmetrics.registerFont(TTFont("VN-Bold", str(FONT_DIR / "arialbd.ttf")))

H1 = ParagraphStyle("H1", fontName="VN-Bold", fontSize=15, spaceAfter=10, spaceBefore=14)
H2 = ParagraphStyle("H2", fontName="VN-Bold", fontSize=12, spaceAfter=6, spaceBefore=10)
P = ParagraphStyle("P", fontName="VN", fontSize=10.5, leading=15, spaceAfter=6)
LI = ParagraphStyle("LI", fontName="VN", fontSize=10.5, leading=15, leftIndent=14, spaceAfter=3, bulletIndent=4)


def doc(filename: str, blocks: list[tuple[str, str]]) -> None:
    """Write one PDF: blocks are (kind, text) with kind in h1/h2/p/li."""
    path = OUT_DIR / filename
    pdf = SimpleDocTemplate(str(path), pagesize=A4,
                            leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=2 * cm, bottomMargin=2 * cm)
    story = []
    for kind, text in blocks:
        if kind == "h1":
            story.append(Paragraph(text, H1))
        elif kind == "h2":
            story.append(Paragraph(text, H2))
        elif kind == "li":
            story.append(Paragraph(f"• {text}", LI))
        else:
            story.append(Paragraph(text, P))
        story.append(Spacer(1, 2))
    pdf.build(story)
    print("wrote", path)


# ---------------------------------------------------------------- docs

doc("huong_dan_sau_cay_ghep_implant.pdf", [
    ("h1", "Hướng dẫn chăm sóc sau cấy ghép implant"),
    ("p", "Tài liệu hướng dẫn bệnh nhân sau phẫu thuật cấy ghép implant nha khoa tại Nha Khoa Đông Nam. Tuân thủ đúng các lưu ý dưới đây giúp implant tích hợp xương tốt và hạn chế biến chứng."),
    ("h2", "24 giờ đầu sau phẫu thuật"),
    ("li", "Cắn gạc vô trùng trong 30 đến 45 phút sau phẫu thuật để cầm máu."),
    ("li", "Chườm lạnh bên má vùng phẫu thuật 15 phút một lần, nghỉ 15 phút, trong 6 giờ đầu để giảm sưng."),
    ("li", "Nghỉ ngơi, tránh vận động mạnh và không súc miệng trong 24 giờ đầu."),
    ("li", "Uống thuốc giảm đau và kháng sinh đúng đơn của bác sĩ, không tự ý ngừng kháng sinh."),
    ("h2", "Chế độ ăn uống"),
    ("li", "24 giờ đầu chỉ ăn thức ăn mềm, nguội như cháo, súp, sữa chua; tránh đồ cay, nóng và đồ uống có gas."),
    ("li", "Từ ngày thứ 2 có thể ăn cơm mềm, tránh nhai trực tiếp lên vùng phẫu thuật trong 2 tuần."),
    ("li", "Không dùng ống hút khi uống nước trong 1 tuần đầu để tránh bong cục máu đông."),
    ("h2", "Vệ sinh răng miệng"),
    ("li", "Súc miệng nước muối sinh lý (1 thìa cà phê muối trong 1 cốc nước ấm) sau mỗi bữa ăn, bắt đầu từ ngày thứ 2."),
    ("li", "Đánh răng nhẹ nhàng bằng bàn chải lông mềm, tránh chải trực tiếp lên vùng phẫu thuật 7 ngày đầu."),
    ("li", "Không dùng chỉ nha khoa vùng phẫu thuật cho đến khi bác sĩ cho phép, thường sau 2 tuần."),
    ("h2", "Dấu hiệu cần tái khám ngay"),
    ("li", "Chảy máu không cầm sau 48 giờ, sưng tăng dần sau ngày thứ 3, đau dữ dội không giảm với thuốc."),
    ("li", "Sốt trên 38 độ C, có mủ hoặc mùi hôi từ vùng phẫu thuật."),
    ("p", "Tái khám định kỳ sau 1 tuần, 1 tháng và 3 tháng để bác sĩ kiểm tra quá trình lành thương và tích hợp implant. Implant cần khoảng 3 đến 6 tháng để tích hợp xương hoàn toàn trước khi phục hình răng sứ."),
])

doc("quy_trinh_nho_rang_khon.pdf", [
    ("h1", "Quy trình nhổ răng khôn"),
    ("p", "Răng khôn (răng số 8) thường mọc lệch, mọc ngầm hoặc thiếu chỗ nên dễ gây viêm, sâu răng lan sang răng số 7. Nha Khoa Đông Nam áp dụng quy trình nhổ răng khôn chuẩn dưới đây."),
    ("h2", "Khám và chẩn đoán"),
    ("li", "Khám lâm sàng kết hợp phim X-quang toàn cảnh hoặc CBCT 3D để đánh giá vị trí chân răng, quan hệ với ống thần kinh hàm dưới và xoang hàm."),
    ("li", "Bác sĩ phân loại độ khó: răng mọc thẳng, mọc nghiêng, mọc ngầm hoàn toàn hoặc mọc ngầm một phần."),
    ("h2", "Trước phẫu thuật"),
    ("li", "Nhịn ăn ít nhất 4 giờ trước phẫu thuật nếu có chỉ định gây mê hoặc an thần."),
    ("li", "Khai báo đầy đủ bệnh nền: tiểu đường, tim mạch, đang dùng thuốc chống đông, dị ứng thuốc tê."),
    ("li", "Uống thuốc kháng sinh dự phòng theo đơn khi có chỉ định, đặc biệt với răng ngầm sâu."),
    ("h2", "Trong phẫu thuật"),
    ("li", "Gây tê tại chỗ bằng thuốc tê articaine hoặc lidocaine; với răng ngầm phức tạp có thể kết hợp gây mê đường tĩnh mạch."),
    ("li", "Răng mọc thẳng: nhổ đơn giản bằng kìm và núm. Răng mọc ngầm: phải mở lợi, khoan xương và cắt nhỏ răng thành từng phần."),
    ("li", "Thời gian phẫu thuật thường 15 đến 45 phút tùy độ khó; nhổ 2 răng cùng lúc chỉ định khi cùng phía và sức khỏe bệnh nhân cho phép."),
    ("h2", "Sau phẫu thuật"),
    ("li", "Cắn gạc 30 đến 45 phút; chườm lạnh 15 phút mỗi lần trong 24 giờ đầu."),
    ("li", "Sưng má đạt đỉnh vào ngày thứ 2 đến 3 rồi giảm dần, hết sau 5 đến 7 ngày."),
    ("li", "Ăn mềm 3 ngày đầu, súc miệng nước muối từ ngày thứ 2, tránh hút thuốc và rượu 1 tuần."),
    ("p", "Chi phí nhổ răng khôn dao động theo độ khó: răng mọc thẳng từ 500.000 đến 1.000.000 VNĐ, răng ngầm một phần từ 1.500.000 đến 3.000.000 VNĐ, răng ngầm hoàn toàn phức tạp từ 3.500.000 đến 6.000.000 VNĐ tùy vị trí và kỹ thuật."),
])

doc("chinh_sach_bao_hanh_dich_vu.pdf", [
    ("h1", "Chính sách bảo hành dịch vụ nha khoa"),
    ("p", "Nha Khoa Đông Nam cam kết bảo hành chất lượng điều trị theo chính sách dưới đây. Bảo hành áp dụng khi bệnh nhân tái khám đúng hẹn và chăm sóc răng miệng theo hướng dẫn."),
    ("h2", "Trám răng thẩm mỹ"),
    ("li", "Bảo hành 2 năm cho miếng trám composite và 5 năm cho trám sứ Inlay/Onlay, tính từ ngày hoàn tất điều trị."),
    ("li", "Bảo hành bao gồm: miếng trám bị mẻ, hở, đổi màu bất thường hoặc sâu tái phát do lỗi kỹ thuật."),
    ("li", "Không bảo hành khi: bệnh nhân nghiến răng không đeo máng nhai, ăn đồ quá cứng gây vỡ, hoặc miếng trám hư do chấn thương tai nạn."),
    ("h2", "Bọc răng sứ"),
    ("li", "Bảo hành 5 năm cho răng sứ kim loại và 10 năm cho răng sứ toàn sứ cao cấp, kèm bảo hành 1 lần thay mão sứ nếu sứ bị vỡ do lỗi vật liệu."),
    ("li", "Bảo hành không áp dụng cho: gãy do cắn vật cứng, răng sứ bị đổi màu do hóa chất, hoặc hư do bệnh nhân không tái khám vệ sinh định kỳ 6 tháng/lần."),
    ("h2", "Cấy ghép implant"),
    ("li", "Bảo hành implant 10 năm về độ tích hợp xương và chức năng; bảo hành mão sứ trên implant 5 năm."),
    ("li", "Điều kiện bảo hành: bệnh nhân phải tái khám 6 tháng/lần, vệ sinh răng miệng đúng cách, không hút thuốc trong thời gian bảo hành."),
    ("h2", "Niềng răng"),
    ("li", "Bảo hành hàm mắc cài và dây cung 12 tháng; mắc cài bị bung do lỗi kỹ thuật được thay miễn phí trong thời gian bảo hành."),
    ("li", "Bệnh nhân niềng răng phải tái khám chỉnh nha mỗi 4 đến 6 tuần; mất hẹn quá 3 lần liên tiếp có thể ảnh hưởng kết quả và bảo hành."),
    ("p", "Để được bảo hành, bệnh nhân cần xuất trình hóa đơn gốc hoặc mã đặt lịch trong hệ thống và giấy hẹn tái khám còn hiệu lực. Bảo hành chỉ áp dụng cho điều trị thực hiện tại Nha Khoa Đông Nam, không chuyển nhượng cho phòng khám khác."),
])

doc("bang_gia_nieng_rang_va_tham_my.pdf", [
    ("h1", "Bảng giá niềng răng và dịch vụ thẩm mỹ"),
    ("p", "Bảng giá tham khảo cho các dịch vụ chỉnh nha và thẩm mỹ răng tại Nha Khoa Đông Nam. Giá cuối cùng được xác định sau khi bác sĩ thăm khám và lên phác đồ điều trị."),
    ("h2", "Niềng răng mắc cài kim loại"),
    ("li", "Mắc cài kim loại chuẩn: trọn gói 25.000.000 đến 35.000.000 VNĐ tùy mức độ lệch lạc, đã bao gồm khám, chụp phim, mắc cài và tái khám trong suốt quá trình."),
    ("li", "Mắc cài sứ thẩm mỹ: trọn gói 35.000.000 đến 50.000.000 VNĐ, mắc cài trong suốt gần như không lộ khi giao tiếp."),
    ("h2", "Niềng răng trong suốt (khay nhựa)"),
    ("li", "Khay nhựa trong suốt (clear aligner): trọn gói 45.000.000 đến 80.000.000 VNĐ cho ca nhẹ đến trung bình, bao gồm bộ khay và kiểm tra định kỳ 6 tuần/lần."),
    ("li", "Ca khó cần kết hợp mắc cài sẽ được báo giá riêng sau khi phân tích phim CBCT."),
    ("h2", "Dịch vụ thẩm mỹ khác"),
    ("li", "Tẩy trắng răng laser tại phòng khám: 2.500.000 đến 4.000.000 VNĐ/lần, hiệu quả sáng rõ sau 1 đến 2 lần."),
    ("li", "Tẩy trắng tại nhà bằng máng khay: 1.500.000 VNĐ, dùng gel carbamide peroxide 10-16% trong 5 đến 7 ngày."),
    ("li", "Dán sứ veneer mặt trước: 4.000.000 đến 6.000.000 VNĐ/răng, cần mài nhẹ 0.3 đến 0.7mm men răng."),
    ("li", "Hàm giả tháo lắp nhựa acrylic: 3.000.000 đến 8.000.000 VNĐ/hàm tùy số răng và chất liệu."),
    ("p", "Thời gian niềng răng trung bình 18 đến 30 tháng cho người lớn và 12 đến 24 tháng cho trẻ em tùy độ tuổi và mức độ lệch. Phòng khám hỗ trợ trả góp 0% lãi suất trong 6 đến 12 tháng cho các ca trên 20.000.000 VNĐ."),
])

doc("huong_dan_cham_soc_rang_mieng.pdf", [
    ("h1", "Hướng dẫn chăm sóc răng miệng đúng cách"),
    ("p", "Chăm sóc răng miệng đúng cách là nền tảng phòng ngừa sâu răng, viêm nướu và hôi miệng. Tài liệu này hướng dẫn chi tiết các bước vệ sinh răng miệng hàng ngày."),
    ("h2", "Đánh răng"),
    ("li", "Đánh răng 2 lần/ngày, sáng sau khi thức dậy và tối trước khi ngủ, mỗi lần 2 đến 3 phút."),
    ("li", "Dùng bàn chải lông mềm, đầu nhỏ để chải được răng trong cùng; thay bàn chải 3 tháng/lần hoặc khi lông xòe."),
    ("li", "Kỹ thuật Bass: đặt lông bàn chải nghiêng 45 độ sát đường viền nướu, rung nhẹ 10 lần mỗi vị trí rồi lăn chổi theo hướng lên/xuống."),
    ("li", "Chải mặt trong, mặt ngoài và mặt nhai của mọi răng; mặt trong răng cửa nên chải dọc theo lông chổi."),
    ("h2", "Kem đánh răng và nước súc miệng"),
    ("li", "Kem đánh răng chứa fluoride 1450 ppm là lựa chọn khuyến nghị cho người lớn; trẻ em dưới 3 tuổi dùng lượng bằng hạt gạo, 3-6 tuổi lượng bằng hạt đậu."),
    ("li", "Nước súc miệng fluoride dùng 1 lần/ngày sau đánh răng giúp giảm sâu răng thêm 20-30%; không dùng cho trẻ dưới 6 tuổi nếu chưa biết nhổ."),
    ("li", "Nước súc miệng kháng khuẩn chlorhexidine 0.12-0.2% chỉ dùng ngắn hạn theo chỉ định của bác sĩ, tối đa 2 tuần vì có thể gây ố vàng răng."),
    ("h2", "Chỉ nha khoa"),
    ("li", "Dùng chỉ nha khoa 1 lần/ngày trước khi đánh răng để làm sạch kẽ răng nơi bàn chải không tới."),
    ("li", "Kéo chỉ nhẹ nhàng xuống dưới đường viền nướu tạo chữ C ôm sát mặt răng, không cưa mạnh gây chảy máu nướu."),
    ("h2", "Thói quen cần tránh"),
    ("li", "Không hút thuốc lá: hút thuốc làm tăng gấp 3-6 lần nguy cơ ung thư miệng và bệnh nướu, đồng thời gây hôi miệng và ố răng."),
    ("li", "Giới hạn đồ uống có gas và nước ngọt có đường; uống xong nên súc miệng nước lọc hoặc đánh răng sau 30 phút."),
    ("li", "Không dùng răng cắn vật cứng như đá, xương, nắp chai; không cắn móng tay."),
    ("p", "Khám răng và vệ sinh chuyên nghiệp định kỳ 6 tháng/lần giúp loại bỏ cao răng dưới nướu mà bàn chải không làm được, đồng thời phát hiện sâu răng sớm khi chưa đau."),
])

doc("quy_trinh_tai_kham_dinh_ky.pdf", [
    ("h1", "Quy trình tái khám định kỳ"),
    ("p", "Tái khám định kỳ 6 tháng/lần giúp duy trì kết quả điều trị và phát hiện sớm các vấn đề răng miệng. Quy trình tái khám tại Nha Khoa Đông Nam như sau."),
    ("h2", "Nội dung buổi tái khám"),
    ("li", "Hỏi bệnh: đánh giá đau, ê buốt, chảy máu nướu, thói quen chăm sóc răng miệng của bệnh nhân trong 6 tháng qua."),
    ("li", "Khám lâm sàng toàn bộ răng: soi sâu răng, kiểm tra miếng trám, mão sứ, implant, khí cụ chỉnh nha."),
    ("li", "Đo túi nướu 6 điểm quanh mỗi răng để đánh giá sức khỏe nướu; túi nướu trên 4mm cần theo dõi hoặc điều trị viêm nha chu."),
    ("li", "Chụp X-quang định kỳ: phim quanh chóp (periapical) vùng răng điều trị và phim toàn cảnh (panoramic) 1-2 năm/lần để kiểm tra chân răng và xương hàm."),
    ("h2", "Vệ sinh chuyên nghiệp"),
    ("li", "Cạo vôi răng siêu âm: loại bỏ cao răng trên và dưới nướu, thời gian 30 đến 60 phút tùy lượng cao."),
    ("li", "Đánh bóng răng bằng cup cao su và pumice giúp loại bỏ vết bẩn, mảng bám; không mài men răng."),
    ("li", "Bôi fluoride gel hoặc varnish lên men răng sau vệ sinh để tăng sức đề kháng, hiệu quả 3 đến 6 tháng."),
    ("h2", "Lịch tái khám theo đối tượng"),
    ("li", "Người lớn và trẻ em khỏe mạnh: 6 tháng/lần."),
    ("li", "Bệnh nhân đái tháo đường, tim mạch hoặc đang niềng răng: 3 đến 4 tháng/lần theo chỉ định bác sĩ."),
    ("li", "Sau cấy implant: tái khám 1 tuần, 1 tháng, 3 tháng và 6 tháng trong năm đầu, sau đó 6 tháng/lần."),
    ("h2", "Chi phí tái khám"),
    ("li", "Khám tổng quát không phát sinh chi phí lớn: thường 100.000 đến 300.000 VNĐ tùy số phim X-quang chụp thêm."),
    ("li", "Vệ sinh răng miệng trọn gói (khám + cạo vôi + đánh bóng + fluoride): 500.000 đến 1.200.000 VNĐ tùy tình trạng cao răng và số răng."),
    ("p", "Bệnh nhân nên đặt lịch tái khám trước khi hết hạn hẹn 1 đến 2 tuần để chọn được khung giờ phù hợp. Phòng khám nhắc lịch qua SMS và Zalo trước mỗi buổi hẹn 1 ngày."),
])

doc("quy_dinh_noi_qu_phong_kham.pdf", [
    ("h1", "Nội quy và quy định phòng khám"),
    ("p", "Để đảm bảo an toàn và trải nghiệm tốt cho tất cả bệnh nhân, Nha Khoa Đông Nam ban hành nội quy phòng khám dưới đây. Vi phạm nội quy có thể bị từ chối phục vụ."),
    ("h2", "Trước khi khám"),
    ("li", "Đến trước giờ hẹn 10 đến 15 phút để hoàn tất thủ tục đăng ký và khai báo bệnh nền."),
    ("li", "Mang theo giấy tờ tùy thân và kết quả xét nghiệm, phim X-quang cũ (nếu có) để bác sĩ tham khảo."),
    ("li", "Báo trước cho lễ tân nếu đang mang thai, cho con bú hoặc có bệnh truyền nhiễm để được sắp xếp phòng khám phù hợp."),
    ("h2", "Trong khu vực phòng khám"),
    ("li", "Bắt buộc đeo khẩu trang trong toàn bộ khu vực chung; có thể tháo khi vào phòng khám riêng để bác sĩ khám."),
    ("li", "Không hút thuốc, không ăn uống trong phòng chờ; nước uống miễn phí đặt tại quầy lễ tân."),
    ("li", "Trẻ em dưới 6 tuổi phải có người lớn đi cùng; trẻ 6-12 tuổi nên có phụ huynh hỗ trợ giữ yên trong khi điều trị."),
    ("li", "Giữ im lặng trong phòng chờ, không sử dụng âm lượng lớn trên điện thoại; khu vực tư vấn riêng tư được bố trí bên phải quầy lễ tân."),
    ("h2", "Đặt lịch và hủy lịch"),
    ("li", "Hủy hoặc đổi lịch trước 4 giờ so với giờ hẹn để tránh phí; hủy sát giờ hoặc không đến hẹn có thể tính phí 100.000 VNĐ cho lần sau."),
    ("li", "Đổi lịch miễn phí tối đa 2 lần cho mỗi ca điều trị; quá 2 lần có thể phải đặt lại lịch chờ."),
    ("li", "Bệnh nhân đến muộn quá 20 phút có thể phải xếp lại hàng chờ hoặc hẹn sang buổi khác tùy lịch bác sĩ."),
    ("h2", "Thanh toán"),
    ("li", "Chấp nhận tiền mặt, thẻ ATM nội địa, thẻ Visa/Master, chuyển khoản và ví điện tử MoMo, ZaloPay."),
    ("li", "Hỗ trợ trả góp 0% qua FE Credit và Home Credit cho đơn hàng trên 10.000.000 VNĐ; hồ sơ duyệt trong 30 phút tại quầy."),
    ("li", "Xuất hóa đơn VAT đỏ khi khách hàng cung cấp thông tin doanh nghiệp trước khi thanh toán."),
    ("p", "Phòng khám không chịu trách nhiệm về tài sản cá nhân để lại trong khu vực chờ; vui lòng giữ gìn điện thoại, túi xách và đồ có giá trị."),
])

doc("chinh_sach_uu_dai_dac_biet.pdf", [
    ("h1", "Chính sách ưu đãi và hỗ trợ đặc biệt"),
    ("p", "Nha Khoa Đông Nam có các chương trình ưu đãi cho nhóm đối tượng đặc biệt nhằm hỗ trợ chăm sóc sức khỏe răng miệng cộng đồng. Ưu đãi áp dụng đến hết 31/12 hàng năm trừ khi có thông báo khác."),
    ("h2", "Ưu đãi theo độ tuổi"),
    ("li", "Trẻ em dưới 6 tuổi: miễn phí khám và tư vấn lần đầu; trám răng sữa và đánh bóng giảm 30%."),
    ("li", "Trẻ em 6-15 tuổi: giảm 20% cho niềng răng mắc cài kim loại và 15% cho vệ sinh răng miệng định kỳ."),
    ("li", "Người cao tuổi từ 65 tuổi: giảm 15% trên tổng hóa đơn cho các dịch vụ điều trị thường quy, không áp dụng cho implant và niềng răng."),
    ("li", "Sinh viên có thẻ sinh viên còn hạn: giảm 10% cho dịch vụ tổng quát, khám ngoài giờ hành chính (sau 18h) được ưu tiên xếp lịch."),
    ("h2", "Ưu đãi theo gói khám tổng quát"),
    ("li", "Gói khám tổng quát định kỳ (khám + chụp phim + cạo vôi + đánh bóng + fluoride): 699.000 VNĐ, tiết kiệm khoảng 40% so với mua lẻ, áp dụng cho khách mới và khách tái khám."),
    ("li", "Gói chăm sóc răng nhạy cảm (khám + trám cổ răng + bôi fluoride): 1.200.000 VNĐ, giảm 25% cho ca nhiều hơn 3 răng."),
    ("li", "Gói implant All-on-4: trọn gói từ 90.000.000 VNĐ/hàm đã bao gồm 4 implant, abutment, mão sứ tạm và mão sứ chính thức; giảm thêm 5% khi đặt cọc trước 30%."),
    ("h2", "Ưu đãi giới thiệu"),
    ("li", "Khách hàng giới thiệu bạn bè đặt lịch thành công: cả hai bên được giảm 200.000 VNĐ cho lần điều trị tiếp theo."),
    ("li", "Giảm 5% cho khách hàng đặt lịch online qua website hoặc ứng dụng trong khung giờ 8h-11h sáng các ngày trong tuần."),
    ("h2", "Điều kiện áp dụng"),
    ("li", "Ưu đãi không cộng dồn với khuyến mãi khác trừ khi ghi rõ trong chương trình; ưu đãi sinh viên và người cao tuổi áp dụng đồng thời tối đa 20%."),
    ("li", "Khách hàng cần xuất trình giấy tờ chứng minh độ tuổi hoặc thân phận tại quầy lễ tân khi thanh toán."),
    ("p", "Phòng khám có quỹ hỗ trợ khám miễn phí cho bệnh nhân ung thư vòm họng, hở hàm ếch và dị tật bẩm sinh; đơn xin hỗ trợ gửi qua hotline 0972.411.411 hoặc email lienhe@nhakhoa-dongnam.vn."),
])

doc("quy_trinh_dieu_tri_ngoai_le.pdf", [
    ("h1", "Quy trình xử lý trường hợp ngoại lệ"),
    ("p", "Tài liệu mô tả cách phòng khám xử lý các tình huống đặc biệt phát sinh trong quá trình khám và điều trị, nhằm đảm bảo an toàn và minh bạch cho bệnh nhân."),
    ("h2", "Trường hợp đau cấp trong giờ hành chính"),
    ("li", "Bệnh nhân đau răng dữ dội được ưu tiên khám ngay không cần hẹn trước, xếp vào nhóm cấp cứu nha khoa."),
    ("li", "Nếu đau do viêm tủy có mủ: chụp phim, gây tê, mở buồng tủy dẫn mủ và đặt thuốc giảm đau; hẹn tái khám trám hoặc điều trị tủy sau 3 đến 5 ngày."),
    ("li", "Nếu sưng lan vùng mặt hoặc sốt trên 38 độ: chỉ định kháng sinh phổ rộng, chụp thêm phim và chuyển tuyến nếu nghi nhiễm trùng lan rộng."),
    ("h2", "Trường hợp dị ứng thuốc tê"),
    ("li", "Bệnh nhân báo dị ứng với lidocaine hoặc articaine được chuyển sang thuốc tê nhóm ester (mepivacaine) sau khi thử nghiệm trên niêm mạc miệng."),
    ("li", "Dị ứng nặng có tiền sử phản vệ: bắt buộc gây mê đường tĩnh mạch hoặc chuyển bệnh viện có khoa gây mê resuscitation."),
    ("h2", "Trường hợp chấn thương răng"),
    ("li", "Răng vĩnh viễn bị bật ra do tai nạn: bệnh nhân cần đến phòng khám trong 30 đến 60 phút, cầm răng bằng thân răng không chạm chân răng, ngâm trong sữa tươi hoặc nước muối sinh lý nếu không đặt lại được."),
    ("li", "Răng sữa trẻ em bị chấn thương: giữ răng sữa trong miệng nếu có thể, không cố định lại răng sữa vì nguy cơ tổn thương mầm răng vĩnh viễn."),
    ("h2", "Trường hợp bệnh nhân sợ hãi"),
    ("li", "Bệnh nhân lo âu nặng được tư vấn tâm lý trước, giải thích từng bước điều trị; có thể hẹn 2-3 buổi làm quen trước khi điều trị."),
    ("li", "Hỗ trợ an thần bằng thuốc uống nhóm benzodiazepine theo chỉ định bác sĩ; trẻ em có thể dùng nitrous oxide (khí cười) với tỷ lệ 30-40% kết hợp oxy."),
    ("p", "Mọi trường hợp ngoại lệ đều được ghi vào hồ sơ bệnh án điện tử và báo cáo bác sĩ phụ trách. Bệnh nhân và người nhà có quyền yêu cầu bản sao hồ sơ bệnh án theo quy định của Bộ Y tế."),
])

if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # The doc() calls above execute at import; nothing else needed here.
