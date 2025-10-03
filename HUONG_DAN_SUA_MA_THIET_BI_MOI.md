
# HƯỚNG DẪN SỬA ĐỔI MÃ THIẾT BỊ MỚI

## Tổng quan
File này hướng dẫn tất cả các thay đổi liên quan đến trường "Mã thiết bị mới" trong hệ thống kiểm tra bảo dưỡng.

## Các file đã sửa đổi

### 1. templates/inspection.html
**Vị trí:** Dòng 47-58  
**Thay đổi:** Đổi label từ "Mã thiết bị:" thành "Mã thiết bị mới:"

```html
<label for="equipment_code_input" class="form-label"><strong>Mã thiết bị mới:</strong></label>
```

**Giải thích:** Thay đổi này giúp người dùng phân biệt rõ ràng hơn giữa mã thiết bị gốc (được hiển thị ở trên) và mã thiết bị mới mà họ nhập vào.

## Các phần liên quan khác (không cần sửa)

### 1. models.py
**Trường database:** `InspectionResult.equipment_code`  
**Mô tả:** Trường này lưu trữ mã thiết bị được nhập từ form kiểm tra  
**Vị trí:** Dòng 138  
**Không cần sửa vì:** Tên cột database không thay đổi, chỉ label hiển thị thay đổi

### 2. main.py
**Function liên quan:** `submit_inspection()`  
**Vị trí:** Dòng 369  
**Code:**
```python
equipment_code_input = request.form.get('equipment_code_input', '')
result.equipment_code = equipment_code_input
```
**Không cần sửa vì:** Logic xử lý form vẫn giữ nguyên, chỉ label thay đổi

### 3. templates/inspection_results.html
**Hiển thị dữ liệu:** Cột "Mã thiết bị" trong bảng kết quả  
**Không cần sửa vì:** Đây là hiển thị dữ liệu đã lưu, không phải nhập liệu

## Lý do thay đổi

1. **Tăng tính rõ ràng:** Label "Mã thiết bị mới" giúp người dùng hiểu rằng đây là trường để nhập mã thiết bị trong quá trình kiểm tra, không phải mã thiết bị gốc

2. **Phân biệt với mã gốc:** Trang kiểm tra đã hiển thị mã thiết bị gốc ở trên (từ database), nên label mới giúp tránh nhầm lẫn

3. **Cải thiện UX:** Người dùng sẽ không bối rối giữa mã thiết bị hiển thị và mã thiết bị cần nhập

## Kiểm tra sau khi sửa

1. Mở trang `/inspection/1` (hoặc bất kỳ ID thiết bị nào)
2. Kiểm tra label hiển thị "Mã thiết bị mới:" ở bên cạnh trường "Người lập:"
3. Thử nhập dữ liệu và submit form
4. Kiểm tra dữ liệu đã được lưu đúng trong database

## Lưu ý

- Chỉ có label hiển thị thay đổi, tên trường input (`equipment_code_input`) vẫn giữ nguyên
- Database schema không thay đổi
- Logic xử lý backend không thay đổi
- Các trang khác hiển thị dữ liệu này không cần sửa

## File Excel Export

Khi export ra Excel, dữ liệu này vẫn được hiển thị với header cũ "Mã thiết bị". Nếu muốn đổi header trong Excel export:

**File:** main.py  
**Function:** `export_excel()` và `export_equipment_excel()`  
**Tìm:** Header "Mã thiết bị"  
**Đổi thành:** "Mã thiết bị mới" (nếu cần)

---
*Cập nhật lần cuối: 03/10/2025*
