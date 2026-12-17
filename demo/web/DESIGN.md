# Hệ thống thiết kế web ViReg-Diff

Sprint 1 dùng nền xanh xám nhạt, panel trắng và xanh hải quân cho điều hướng, chữ số thống kê và trạng thái đang chọn. Thanh đầu trang chứa hai lối vào Saved Results và Cache Replay. Thanh công cụ bên dưới chứa bộ chọn cấu hình/cặp hoặc nút thay file theo ngữ cảnh. Tổng quan và thanh công cụ dùng khoảng cách ngang đồng nhất với workspace. Workspace giữ danh sách, hai bản văn và khu vực chi tiết có resize. Các tab chi tiết hỗ trợ mũi tên trái/phải và Home/End.

Sinh bằng skill `ui-ux-pro-max` (truy vấn `--design-system` cho công cụ so sánh văn bản pháp lý, cùng các truy vấn
`typography`, `google-fonts`, `ux`, `html-tailwind`), rồi chỉnh tay ở những chỗ ghi rõ bên dưới.
Token nằm trong `src/index.css` (khối `@theme static` của Tailwind v4). Chỉ có giao diện sáng.

Bối cảnh: đọc văn bản quy định tiếng Việt dài, hai cột bản cũ / bản mới. Người xem là giảng viên chấm đồ án,
nên ưu tiên dễ đọc, trung tính, nghiêm túc (phong cách "Swiss Modernism 2.0": lưới rõ, ít trang trí).

## Màu nền và chữ

| Vai trò | Token | Hex | Ghi chú |
|---|---|---|---|
| Nền trang | `background` | `#F1F5F8` | |
| Chữ chính | `foreground` | `#14263A` | |
| Thẻ / cột văn bản | `card` | `#FFFFFF` | |
| Nền phụ | `muted` | `#EAF0F5` | |
| Chữ phụ | `muted-foreground` | `#465C70` | |
| Viền | `border` | `#D9E3EC` | |
| Màu chính | `primary` | `#174A77` | chữ trên nút: `on-primary` `#FFFFFF` |
| Nền đang chọn | `primary-soft` | `#E7F1FB` | dùng cho thẻ đang chọn và ghi chú replay |
| Vòng focus | `ring` | `#215C95` | |

## Bảng màu 10 nhãn

Mỗi nhãn có ba màu: nền chip (`-bg`), chữ chip (`-fg`), và màu đậm (`-edge`) dùng cho viền chip hoặc vạch dọc bên trái thẻ thay đổi.

| Nhãn | Mã ngắn | Tên hiển thị | Nền chip | Chữ chip | Viền/vạch | Tương phản chữ/nền | Viền so với trắng | Tiền tố token |
|---|---|---|---|---|---|---|---|---|
| `ADDED` | **ADD** | Thêm mới | `#DCFCE7` | `#14532D` | `#16A34A` | 8.3:1 | 3.3:1 | `label-added` |
| `DELETED` | **DEL** | Bãi bỏ | `#FEE2E2` | `#7F1D1D` | `#DC2626` | 8.2:1 | 4.83:1 | `label-deleted` |
| `MOVED` | **MOV** | Di chuyển | `#EDE9FE` | `#4C1D95` | `#7C3AED` | 9.23:1 | 5.7:1 | `label-moved` |
| `REWORDED` | **RWD** | Diễn đạt lại | `#E0F2FE` | `#0C4A6E` | `#0284C7` | 8.24:1 | 4.1:1 | `label-reworded` |
| `MODIFIED_NUMBER` | **NUM** | Sửa số liệu | `#FEF3C7` | `#78350F` | `#D97706` | 8.15:1 | 3.19:1 | `label-number` |
| `MODIFIED_CONDITION` | **CND** | Sửa điều kiện | `#FFEDD5` | `#7C2D12` | `#EA580C` | 8.18:1 | 3.56:1 | `label-condition` |
| `MODIFIED_SCOPE` | **SCP** | Sửa phạm vi | `#CCFBF1` | `#134E4A` | `#0D9488` | 8.41:1 | 3.74:1 | `label-scope` |
| `MODIFIED_OBLIGATION` | **OBL** | Sửa nghĩa vụ | `#FCE7F3` | `#831843` | `#DB2777` | 8.21:1 | 4.6:1 | `label-obligation` |
| `MODIFIED_DEADLINE` | **DDL** | Sửa thời hạn | `#E0E7FF` | `#312E81` | `#4F46E5` | 9.27:1 | 6.29:1 | `label-deadline` |
| `UNCHANGED` | **UNC** | Không đổi | `#F1F5F9` | `#334155` | `#64748B` | 9.45:1 | 4.76:1 | `label-unchanged` |

- Chữ chip đều đạt từ 8:1 trở lên (chuẩn WCAG AA là 4.5:1). Màu viền đều đạt ít nhất 3:1 so với nền trắng
  (ngưỡng cho thành phần giao diện).
- **Màu không phải tín hiệu chính.** Mười sắc độ không thể phân biệt hết với người mù màu: các cặp xanh lá/đỏ,
  vàng hổ phách/cam, tím/chàm, xanh da trời/xanh ngọc sẽ lẫn nhau. Vì vậy mọi chip **luôn in mã ngắn** (ADD, DEL, …)
  bằng `font-mono` đậm, kèm tên hiển thị hoặc `title` là mã đầy đủ. Không dùng emoji làm biểu tượng nhãn.
- `UNCHANGED` dùng màu xám để lùi lại phía sau, vì đó là nhãn ít cần chú ý nhất.

### Dùng trong component (Task 7.7)

Tailwind v4 chỉ sinh class nào xuất hiện **nguyên văn** trong mã nguồn. Không ghép chuỗi kiểu `bg-label-${x}-bg`.
Hãy dùng một bảng tra cứu viết sẵn (đã có: `LABEL_STYLE` trong `src/styles.ts`), ví dụ:

```ts
const LABEL_STYLE: Record<Label, { code: string; name: string; chip: string; edge: string }> = {
  ADDED: { code: 'ADD', name: 'Thêm mới', chip: 'bg-label-added-bg text-label-added-fg border-label-added-edge', edge: 'border-l-label-added-edge' },
  // ...
}
```

Vì token khai báo bằng `@theme static`, các biến CSS (`var(--color-label-added-bg)`, …) luôn có trong CSS build,
nên cũng có thể dùng trong `style={...}` khi cần.

Kiểu chip: `inline-flex items-center gap-1 rounded border px-2 py-0.5 text-xs font-semibold`, mã ngắn trong `font-mono`.

## Cờ `indirect` và `error`

Hai cờ này phải nổi hơn chip nhãn, nên dùng nền đặc, chữ trắng, không dùng nền nhạt như chip nhãn.

| Cờ | Ký hiệu + chữ | Nền | Chữ | Tương phản | Token |
|---|---|---|---|---|---|
| Thay đổi gián tiếp | biểu tượng mũi tên rẽ (SVG) + `Gián tiếp` (kèm tên điều khoản trong `via_refs` ngay sau) | `#1D4ED8` | `#FFFFFF` | 6.7:1 | `indirect` / `on-indirect` |
| Lỗi schema LLM | biểu tượng tam giác cảnh báo (SVG) + `Lỗi` | `#B91C1C` | `#FFFFFF` | 6.47:1 | `error` / `on-error` |

- Biểu tượng là SVG nội tuyến tự vẽ trong `src/components/Badges.tsx` (cỡ 14px, nét 1.75, `stroke="currentColor"`,
  `aria-hidden="true"`), luôn đứng cạnh chữ. Không dùng ký tự `↪`/`⚠` hay emoji (font mỗi máy vẽ khác nhau), không thêm gói icon.
- Thẻ thay đổi có `error` dùng thêm nền `error-soft` (`#FEF2F2`) và viền trái `error`, rồi in nguyên văn thông báo lỗi.
  Thay đổi có `labels` rỗng vẫn hiện thẻ, với chữ "Không có nhãn" thay cho chip.
- Cờ luôn có chữ, không chỉ có biểu tượng hay màu.

## Tô sáng đoạn văn bản

- Đoạn được đánh dấu (`marked: true` từ `segments()` trong `src/utils/highlight.ts`) hiển thị bằng `<mark>`:
  nền `mark` `#FEF08A`, gạch chân 2px màu `mark-edge` `#A16207`, chữ giữ màu `foreground` (15.34:1).
  Gạch chân là tín hiệu thứ hai ngoài màu nền.
- Thay đổi đang được chọn dùng nền `mark-active` `#FDE047` (13.54:1). Màn hình xem hiện chỉ tô đoạn của thay đổi đang chọn,
  nên mọi `<mark>` dùng `bg-mark-active`; `mark` để dành nếu sau này tô cả các thay đổi khác.
- Class gợi ý: `rounded-sm bg-mark text-foreground underline decoration-mark-edge decoration-2 underline-offset-2 [box-decoration-break:clone]`.
  Không thêm padding cho `<mark>` để chữ không bị xô dịch.
- **Đoạn chồng nhau hoặc kề nhau:** `segments()` đã gộp chúng thành một đoạn liền, nên trên màn hình chỉ thấy **một** khối tô
  liên tục, không có chỗ đậm hơn ở phần chồng và không có khe giữa hai đoạn kề. Câu trích dẫn có `char_start = char_end = -1`
  (không định vị được) bị bỏ khi tô, nhưng vẫn in nguyên văn trong danh sách trích dẫn của thẻ.

## Tên điều khoản

- Hiển thị tên đọc được ("Khoản 1 Điều 2") thay cho id ngắn ("d2/k1"). Tên lấy từ cây văn bản trong bundle, qua các hàm
  trong `src/utils/refs.ts`: `clauseLabel` (một id), `rowLabel` (dòng trong danh sách), `sidedLabel` (kèm "· bản cũ" khi
  chỗ đó chưa có tên bản). Không tìm thấy node thì dùng id ngắn.
- Dòng thay đổi: "Khoản 1 Điều 2 → Khoản 1 Điều 3". Hai bên đọc giống nhau thì in một lần, trừ `MOVED` (vẫn in cả hai).
  Bên rỗng in "— (không có ở bản cũ)" hoặc "— (không có ở bản mới)". Nhiều id nối bằng ", ".
- Id ngắn luôn còn trong `title` (tooltip) cho người xem kỹ thuật. Ghi chú kiểm chứng vẫn dùng id ngắn.
- Tên điều khoản dùng font thường; `font-mono` chỉ dành cho mã nhãn, id và tên phương pháp.

## Thanh chia (Splitter)

- Ba ranh giới kéo được bằng chuột (`src/components/Splitter.tsx`): danh sách | vùng phải (tối thiểu 14rem, tối đa 40% bề rộng),
  bản cũ | bản mới (mỗi bên ít nhất 25%), hàng văn bản | chi tiết (mỗi phần ít nhất 20% chiều cao).
- Mỗi thanh là một track lưới 1px màu `border` (thay cho viền cũ), khi hover, kéo hoặc focus đổi sang `primary`.
  Vùng bấm rộng 8px, nằm trên vạch và lấn sang phải (hoặc xuống dưới) để không che thanh cuộn của khung bên trái.
  Con trỏ `col-resize` / `row-resize`; trong lúc kéo `body` bị tắt chọn chữ.
- Bàn phím: `role="separator"` có `aria-valuenow/min/max` (tính theo %), mũi tên trái/phải hoặc lên/xuống dời 2%
  (Shift: 10%), Home/End về giới hạn, nhấp đúp về mặc định. Vòng focus dùng `FOCUS_RING`.
- Mặc định bằng bố cục cũ (danh sách 18rem, 21rem từ `xl`; hai cột 1:1; hàng 3:2). Kích thước lưu trong `localStorage`
  khóa `vireg-demo-layout`; khi đọc lại, giá trị sai bị bỏ qua, giá trị ngoài giới hạn bị kẹp lại (`src/utils/layout.ts`).

## Font

- **Be Vietnam Pro** dùng các tệp gốc hỗ trợ chữ tiếng Việt, cỡ 400/500/600/700 và 400 nghiêng.
  Font và giấy phép OFL nằm trong `public/fonts/`, nạp cùng origin với `font-display: swap`.
- Thay đổi so với gợi ý của skill: skill đề xuất cặp EB Garamond + Lato, nhưng **Lato không có subset tiếng Việt**
  (cơ sở dữ liệu font của skill chỉ ghi `latin | latin-ext`), nên dấu tiếng Việt sẽ rơi về font khác. Dùng một họ font
  cho cả tiêu đề và thân bài để giảm tải.
- Font dự phòng khi tệp font cục bộ chưa tải xong: `"Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif` (Segoe UI trên Windows
  có đủ dấu tiếng Việt). Mã ngắn của nhãn dùng `font-mono` (`ui-monospace, "Cascadia Mono", Consolas, …`), chỉ có ký tự ASCII.
- Thân văn bản dùng cỡ 15px, lên 16px từ `2xl`, với khoảng cách dòng 1,75. Chú thích và chip dùng 12–14px.
  Mỗi cột văn bản rộng tối đa khoảng 75 ký tự (`max-w-prose`) để dễ đọc.

## Khoảng cách

Dùng thang mặc định của Tailwind (bội của 4px): `1` = 4px, `2` = 8px, `3` = 12px, `4` = 16px, `6` = 24px, `8` = 32px.

- Bên trong chip: `px-2 py-0.5`, khoảng cách giữa các chip `gap-1`.
- Bên trong thẻ thay đổi: `p-3` hoặc `p-4`, giữa các thẻ `gap-3`.
- Giữa hai cột văn bản và giữa các khu vực lớn: `gap-6`; lề trang `p-6`.

## Khả năng truy cập

- Vòng focus nhìn thấy được, không tắt outline: dùng hằng `FOCUS_RING` trong `src/styles.ts`
  (`focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring`).
- Mọi phần tử bấm được có `cursor-pointer` và chữ hoặc `aria-label`.
- Hiệu ứng chuyển trạng thái 150–200ms, tắt khi `prefers-reduced-motion`.
