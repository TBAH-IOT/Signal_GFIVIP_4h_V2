# V2 model specification

Tất cả thời gian nội bộ là Unix milliseconds UTC. Đánh giá từ 2026-05-01 00:00 UTC, với 689 nến warmup trước mốc này. Chỉ dùng nến 15 phút **đã đóng** để tạo tín hiệu; nến hiện tại chỉ đóng góp giá open đã biết cho entry, exit và mark-to-market.

```text
MOM16[t] = close[t] / close[t−16] − 1
MOM_Q03[t] = rolling_quantile_0.03(MOM16[t−671..t], min_periods=168)
BASIS[t] = close premium index Binance USD-M của cùng nến
active[t] = MOM16[t] <= MOM_Q03[t]
            AND rolling_quantile_0.99(MOM16) > MOM_Q03[t]
            AND BASIS[t] <= −0.001
onset[t] = active[t] AND NOT active[t−1]
entry_time = open_time[t] + 15 phút
exit_time = entry_time + 16 × 15 phút
entry_price = open(entry_time)
exit_price = open(exit_time)
```

MOM quantile bao gồm chính nến tín hiệu đã đóng, giống cơ chế rolling của V1. BASIS là giá close của `/fapi/v1/premiumIndexKlines` (dimensionless); `−0.001 = −0,10% = −10 bps`. Không dùng premium của nến chưa đóng, không điền giá trị BASIS thiếu. Khi BASIS thiếu, hệ thống giữ snapshot trước và báo lỗi dữ liệu.

Danh mục: 20 coin theo thứ tự trong `mom_basis/model.py`, vốn ban đầu 10.000 USDT, budget cố định 500 USDT/lệnh. Khi nhiều coin vào cùng thời điểm, xử lý theo thứ tự coin. Bỏ onset khi cùng coin còn mở hoặc không đủ cash. Giải phóng cash tại thời điểm exit trước khi xét entry cùng timestamp. Không có vay, SL, TP hoặc DCA.

Chi phí và lợi nhuận theo V1: `notional = 500 / 1.0005`, `gross_pnl = notional × (exit / entry − 1)`, `total_cost = notional × 0.001`, `net_pnl = gross_pnl − total_cost`. Winrate/PnL chỉ tính lệnh đã đóng; drawdown dựa trên equity mark-to-market mỗi 15 phút. Forecast chỉ học từ lệnh đã kết thúc trước entry, được đóng băng khi tạo lệnh.

Winrate trước phí = số lệnh đã đóng có `gross_pnl > 0` / tổng số lệnh đã đóng. Winrate sau phí dùng điều kiện `net_pnl > 0` với cùng mẫu số. Lệnh hòa vốn vẫn nằm trong tổng số lệnh đã đóng. Giao diện dùng winrate trước phí và PnL sau phí.

Max drawdown dùng `equity[t] / max(equity[0..t]) − 1`, với mốc đầu là vốn ban đầu. Equity gồm PnL sau phí của lệnh đã đóng và giá trị mark-to-market của lệnh đang mở mỗi 15 phút. Lệnh đang mở đã ghi nhận 5 bps chi phí vào lệnh; khi đóng, hệ thống ghi nhận đủ 10 bps tổng hai đầu.

Model ID, profile ID, signal ID và state V2 đều khác V1. Dữ liệu thị trường có thể dùng chung nguồn Binance nhưng sổ lệnh, thông báo và thống kê không trộn. Backfill không tạo thông báo live cũ; chỉ tín hiệu được worker phát hiện đúng ranh giới nến mới có thể phát thông báo live.
