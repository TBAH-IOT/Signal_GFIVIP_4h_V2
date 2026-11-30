# Signal_GFIVIP_4h V2

V2 là một repo và dịch vụ local riêng để so sánh với [V1](https://github.com/TBAH-IOT/Signal_GFIVIP_4h). V2 dùng **MOM16 quantile 3% + BASIS cố định ≤ −0,10%**. Giao diện, API, model ID, signal ID, SQLite state và cổng chạy của V2 tách khỏi V1. Cả hai chỉ theo dõi lệnh mô phỏng; không gửi lệnh tới sàn.

## Chạy hai web cùng lúc

| Bản | Repo | Web local | Quy tắc |
| --- | --- | --- | --- |
| V1 | `Signal_GFIVIP_4h` | http://127.0.0.1:8765 | MOM16 quantile 1% + BASIS quantile 1% |
| V2 | `Signal_GFIVIP_4h_V2` | http://127.0.0.1:8766 | MOM16 quantile 3% + BASIS ≤ −0,10% |

Trên Windows, cần Python 3.13 và kết nối Internet. Trong từng thư mục repo, chạy `./install.ps1`, sau đó `./start_live.ps1` trong hai cửa sổ PowerShell riêng. Mỗi repo dùng `state/model.sqlite3` riêng theo mặc định. `start_offline.ps1` chỉ xem snapshot đã đóng gói. Có thể chạy `python -m mom_basis serve --mode live --port 8766 --state-dir state_v2` để chỉ định state V2 khác. Backend tự tải bù nến Binance sau lần đầu chạy và tiếp tục cập nhật mỗi 15 phút.

Sau khi khởi động V2, mở http://127.0.0.1:8766. Giữ cửa sổ PowerShell chạy dịch vụ và nhấn `Ctrl+C` khi muốn dừng.

### Kiểm tra đồng bộ live

Trong cửa sổ PowerShell khác, kiểm tra trạng thái bằng lệnh sau.

```powershell
Invoke-RestMethod http://127.0.0.1:8766/api/health |
    Select-Object mode, data_current, data_as_of_ms, feed_stale
```

Khi dữ liệu đã bắt kịp nến Binance hiện tại, `mode` là `live`, `data_current` là `True` và `feed_stale` là `False`. `data_as_of_ms` là mốc dữ liệu theo Unix milliseconds UTC. Lần khởi động đầu có thể cần chờ tải bù lịch sử.

## Cấu hình V2

- 20 coin cố định: BTC, ETH, SOL, ZEC, BNB, XRP, NEAR, DOGE, UNI, SUI, ENA, LINK, AVAX, ADA, BCH, FIL, LTC, DOT, ARB, AAVE.
- Bắt đầu đánh giá: **01/05/2026 00:00 UTC**; 689 nến trước đó chỉ làm warmup.
- MOM16 = `close[t] / close[t−16] − 1`, dưới hoặc bằng quantile 3% của 672 nến 15 phút gần nhất, tối thiểu 168 quan sát hợp lệ.
- BASIS = **close của Binance USD-M `/fapi/v1/premiumIndexKlines`**, dưới hoặc bằng `−0.001` (−0,10%). Đây không phải funding rate hoặc endpoint `/futures/data/basis`.
- Chỉ mở khi điều kiện kết hợp chuyển từ không đạt sang đạt; vào ở open nến 15 phút tiếp theo và thoát sau đúng 16 nến (4 giờ).
- Vốn chung 10.000 USDT, 500 USDT/lệnh, không chồng vị thế cùng coin, không vay, không SL/TP/DCA. Chi phí giả định 10 bps (0,1%) **tổng hai đầu**.

Chi tiết công thức và tính nhân quả ở [docs/MODEL_SPEC.md](docs/MODEL_SPEC.md).

Giao diện hiển thị **winrate trước phí** trên các lệnh đã đóng. **PnL sau phí** đã trừ chi phí giả định 10 bps tổng hai đầu. **Max drawdown** tính trên equity mark-to-market mỗi 15 phút, đã ghi nhận chi phí theo thời điểm vào và đóng lệnh.

## Snapshot đóng gói và kiểm tra

Snapshot Binance 20 coin trong `data/continuous` có checksum SHA-256 trong `manifest.json`, đến **28/11/2026 16:30 giờ Việt Nam**. Replay tại snapshot đó: **584 lệnh đã đóng, winrate trước chi phí 63,70%, sau chi phí 61,47%, lãi ròng 1.782,13 USDT, max drawdown −3,89%**. Đây là kết quả mô phỏng theo open của nến, không phải khớp lệnh thực tế. Lần chạy live tiếp theo có thể cho số mới hơn.

```powershell
python -m mom_basis replay
python -m mom_basis sync
python -m pytest -q
```

`replay` kiểm tra checksum và tính lại toàn bộ danh mục từ dữ liệu đóng gói. `sync` tải đến ranh giới nến Binance hiện tại, dùng state riêng của V2. API `/api/model` công bố rõ `mom_quantile=0.03`, `basis_threshold=-0.001` và `profile_id` V2. API `/api/health` cho biết mốc dữ liệu và trạng thái live. So sánh V1/V2 cùng thời điểm ở [docs/COMPARISON.md](docs/COMPARISON.md).
