# So sánh V1 và V2 tại snapshot 28/11/2026 16:30 (giờ Việt Nam)

| Chỉ số | V1: MOM 1% + BASIS quantile 1% | V2: MOM 3% + BASIS ≤ −0,10% |
| --- | ---: | ---: |
| Lệnh đã đóng | 301 | 584 |
| Winrate trước chi phí | 64,78% | 63,70% |
| Winrate sau chi phí | 62,13% | 61,47% |
| Lãi ròng | +886,51 USDT | +1.782,13 USDT |
| Max drawdown | −4,53% | −3,89% |

Hai bản giữ cùng 20 coin, thời điểm bắt đầu 01/05/2026 00:00 UTC, vốn 10.000 USDT, 500 USDT/lệnh, giữ 4 giờ và chi phí giả định 0,1% hai chiều. Chỉ quy tắc MOM/BASIS thay đổi. Các số trên là backtest theo dữ liệu Binance đã đóng gói; cả hai web live sẽ tự cập nhật và có thể thay đổi số. Xem `data/continuous/manifest.json` và chạy `python -m mom_basis replay` để tái tạo V2.

V2 tạo 6 lệnh sau 21/11/2026 15:15 giờ Việt Nam đến mốc snapshot: 1 thắng, 5 thua, lỗ ròng 66,60 USDT. Vì vậy kết quả toàn kỳ cao hơn không đồng nghĩa tín hiệu gần đây tốt hơn. Các ngưỡng đã được khảo sát trên cùng lịch sử; cần đánh giá thêm bằng dữ liệu mới trước khi coi kết quả là khả năng dự báo.
