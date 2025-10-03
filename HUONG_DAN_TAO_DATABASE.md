
# 📘 HƯỚNG DẪN TẠO DATABASE CHO HỆ THỐNG KIỂM TRA BẢO DƯỠNG THIẾT BỊ

## 📋 MỤC LỤC

1. [Tạo Database trên Replit](#1-tạo-database-trên-replit)
2. [Tạo Database trên máy Local](#2-tạo-database-trên-máy-local)
3. [Cấu trúc Database](#3-cấu-trúc-database)
4. [Khởi tạo dữ liệu mẫu](#4-khởi-tạo-dữ-liệu-mẫu)
5. [Kết nối từ ứng dụng](#5-kết-nối-từ-ứng-dụng)

---

## 1. TẠO DATABASE TRÊN REPLIT

### Bước 1: Mở Database Tool

1. Mở tab mới trong Replit
2. Gõ "Database" vào ô tìm kiếm
3. Click vào "Database" trong danh sách

<img src="https://docimg.replit.com/images/hosting/databases/pgopentab.png" alt="Open Database" width="400"/>

### Bước 2: Tạo PostgreSQL Database

1. Trong panel "Database", click nút **"Create a database"**
2. Replit sẽ tự động:
   - Tạo PostgreSQL database (phiên bản 15)
   - Thiết lập biến môi trường `DATABASE_URL`
   - Cấu hình kết nối tự động

<img src="https://docimg.replit.com/images/hosting/databases/pgbuy2.png" alt="Create Database" width="400"/>

### Bước 3: Xem thông tin kết nối

1. Trong tab "Database", chọn tab **"env"**
2. Bạn sẽ thấy các biến môi trường:
   - `DATABASE_URL`: URL kết nối đầy đủ
   - Các thông tin kết nối khác (host, port, username, password)

<img src="https://docimg.replit.com/images/hosting/databases/pgvar2.png" alt="Database Variables" width="400"/>

### Bước 4: Khởi tạo bảng và dữ liệu

```bash
# Chạy script khởi tạo dữ liệu mẫu
python init_sample_data.py
```

**Dữ liệu mẫu sẽ bao gồm:**
- 3 bộ phận (Xưởng A, Xưởng B, Phòng Kỹ Thuật)
- 4 tài khoản người dùng (1 admin + 3 user)
- 3 loại máy (CNC, Máy ép, Máy hàn)
- 3 thiết bị mẫu
- 10 tiêu chí kiểm tra

### ✅ Hoàn tất!

Database đã sẵn sàng sử dụng. Ứng dụng sẽ tự động kết nối thông qua biến môi trường `DATABASE_URL`.

---

## 2. TẠO DATABASE TRÊN MÁY LOCAL

### A. Trên Windows

#### Bước 1: Cài đặt PostgreSQL

1. Tải PostgreSQL từ: https://www.postgresql.org/download/windows/
2. Chạy file cài đặt
3. Trong quá trình cài đặt:
   - **Port:** Giữ mặc định `5432`
   - **Username:** `postgres`
   - **Password:** Nhập mật khẩu (ví dụ: `postgres123`)
   - Ghi nhớ mật khẩu này!

#### Bước 2: Tạo Database

**Cách 1: Sử dụng pgAdmin (GUI)**

1. Mở pgAdmin (đã cài cùng PostgreSQL)
2. Đăng nhập bằng password đã đặt
3. Right-click "Databases" → "Create" → "Database"
4. Nhập tên: `equipment_maintenance`
5. Click "Save"

**Cách 2: Sử dụng Command Line**

```cmd
# Mở Command Prompt
# Đăng nhập PostgreSQL
psql -U postgres

# Trong PostgreSQL console
CREATE DATABASE equipment_maintenance;

# Kiểm tra database đã tạo
\l

# Thoát
\q
```

---

### B. Trên macOS

#### Bước 1: Cài đặt PostgreSQL

```bash
# Cài đặt Homebrew (nếu chưa có)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# Cài đặt PostgreSQL
brew install postgresql@15

# Khởi động PostgreSQL
brew services start postgresql@15
```

#### Bước 2: Tạo Database

```bash
# Tạo database
createdb equipment_maintenance

# Hoặc dùng psql
psql postgres
CREATE DATABASE equipment_maintenance;
\q
```

---

### C. Trên Linux (Ubuntu/Debian)

#### Bước 1: Cài đặt PostgreSQL

```bash
# Cập nhật package list
sudo apt update

# Cài đặt PostgreSQL
sudo apt install postgresql postgresql-contrib

# Khởi động service
sudo systemctl start postgresql
sudo systemctl enable postgresql
```

#### Bước 2: Tạo Database

```bash
# Chuyển sang user postgres
sudo -u postgres psql

# Trong PostgreSQL console
CREATE DATABASE equipment_maintenance;

# Tạo user cho ứng dụng (tùy chọn)
CREATE USER app_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE equipment_maintenance TO app_user;

# Thoát
\q
```

---

## 3. CẤU TRÚC DATABASE

### Sơ đồ quan hệ các bảng:

```
┌─────────────────┐
│   Department    │
│ ─────────────── │
│ id              │
│ code            │
│ name            │
│ description     │
└─────────────────┘
         │
         │ 1:N
         ↓
┌─────────────────┐      ┌─────────────────┐
│      User       │      │  MachineType    │
│ ─────────────── │      │ ─────────────── │
│ id              │      │ id              │
│ username        │      │ code            │
│ password        │      │ name            │
│ full_name       │      │ maintenance_    │
│ role            │      │   cycle         │
│ department_id   │      │ department_id   │
└─────────────────┘      └─────────────────┘
                                  │
                                  │ 1:N
                                  ↓
                         ┌─────────────────┐
                         │   Equipment     │
                         │ ─────────────── │
                         │ id              │
                         │ code            │
                         │ name            │
                         │ machine_type_id │
                         │ department_id   │
                         │ qr_code         │
                         └─────────────────┘
                                  │
                                  │ 1:N
                                  ↓
                         ┌─────────────────────┐
                         │ InspectionRecord    │
                         │ ─────────────────── │
                         │ id                  │
                         │ equipment_id        │
                         │ inspection_date     │
                         │ inspector_name      │
                         └─────────────────────┘
                                  │
                                  │ 1:N
                                  ↓
                         ┌─────────────────────┐
                         │ InspectionResult    │
                         │ ─────────────────── │
                         │ id                  │
                         │ record_id           │
                         │ criteria_id         │
                         │ actual_issue        │
                         │ root_cause          │
                         │ countermeasure      │
                         │ evaluation_before   │
                         │ evaluation_after    │
                         └─────────────────────┘
                                  │
                                  │ N:1
                                  ↓
                         ┌─────────────────────┐
                         │ InspectionCriteria  │
                         │ ─────────────────── │
                         │ id                  │
                         │ name                │
                         │ evaluation_standard │
                         │ evaluation_method   │
                         │ is_global           │
                         │ order               │
                         └─────────────────────┘
```

### Các bảng chính:

#### 1. **department** - Bộ phận
- Quản lý các bộ phận trong công ty
- Mỗi user và thiết bị thuộc một bộ phận

#### 2. **user** - Người dùng
- Tài khoản đăng nhập
- Phân quyền: admin hoặc user
- Liên kết với bộ phận

#### 3. **machine_type** - Loại máy
- Phân loại thiết bị
- Có chu kỳ bảo dưỡng riêng
- Liên kết với bộ phận

#### 4. **equipment** - Thiết bị
- Thông tin chi tiết thiết bị
- Có QR code để quét
- Thuộc một loại máy

#### 5. **inspection_criteria** - Hạng mục kiểm tra
- Tiêu chuẩn đánh giá
- Có thể là global hoặc theo loại máy
- Liên kết nhiều-nhiều với machine_type

#### 6. **inspection_record** - Bản ghi kiểm tra
- Lưu thông tin phiên kiểm tra
- Liên kết với thiết bị

#### 7. **inspection_result** - Kết quả kiểm tra
- Kết quả chi tiết từng hạng mục
- Liên kết với record và criteria

#### 8. **external_equipment** - Thiết bị ngoài
- Dữ liệu import từ hệ thống khác
- Có thể chuyển sang bảng equipment

---

## 4. KHỞI TẠO DỮ LIỆU MẪU

### Bước 1: Cấu hình biến môi trường

Tạo file `.env` trong thư mục dự án:

```env
# PostgreSQL Connection
DATABASE_URL=postgresql://postgres:postgres123@localhost:5432/equipment_maintenance

# Session Secret
SESSION_SECRET=your-secret-key-change-this
```

**Lưu ý:**
- Thay `postgres123` bằng password PostgreSQL của bạn
- Thay `localhost` nếu database ở server khác
- Tạo session secret ngẫu nhiên dài

### Bước 2: Chạy script khởi tạo

```bash
# Script chính - tạo bảng và dữ liệu mẫu cơ bản
python init_sample_data.py
```

**Kết quả:**
```
🚀 Starting sample data initialization...
✅ Database tables created
📁 Creating departments...
  ✓ Created 3 departments
👥 Creating users...
  ✓ Created 4 users
    - admin / admin123 (Admin)
    - user_sx_a / 123456 (Xưởng A)
    - user_sx_b / 123456 (Xưởng B)
    - user_kt / 123456 (Kỹ Thuật)
🏭 Creating machine types...
  ✓ Created 3 machine types
⚙️ Creating equipment...
  ✓ Created 3 equipment items
📋 Creating global inspection criteria...
  ✓ Created 4 global criteria
📝 Creating machine-type specific criteria...
  ✓ Created machine-type specific criteria
    - CNC: 2 criteria
    - Press: 2 criteria
    - Weld: 2 criteria
✅ Sample data initialization completed successfully!
```

### Bước 3: Thêm dữ liệu mẫu bổ sung (tùy chọn)

```bash
# Thêm nhiều dữ liệu hơn để test
python add_more_sample_data.py
```

**Kết quả:**
```
🚀 Bắt đầu thêm dữ liệu mẫu...
📁 Thêm bộ phận...
  ✓ Đã thêm bộ phận, tổng: 8
👥 Thêm người dùng...
  ✓ Đã thêm người dùng, tổng: 9
🏭 Thêm loại máy...
  ✓ Đã thêm loại máy, tổng: 8
⚙️ Thêm thiết bị...
  ✓ Đã thêm thiết bị, tổng: 13
📋 Thêm hạng mục kiểm tra...
  ✓ Đã thêm hạng mục kiểm tra, tổng: 20
📦 Thêm thiết bị external...
  ✓ Đã thêm thiết bị external, tổng: 10
✅ Hoàn thành thêm dữ liệu!
```

---

## 5. KẾT NỐI TỪ ỨNG DỤNG

### A. Cấu hình kết nối trong Python

Ứng dụng sử dụng SQLAlchemy để kết nối database:

```python
# database.py
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy.orm import DeclarativeBase

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)
```

```python
# main.py
import os
from flask import Flask
from database import db

app = Flask(__name__)

# Lấy DATABASE_URL từ biến môi trường
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")

# Cấu hình connection pool
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,  # Recycle connections sau 5 phút
    "pool_pre_ping": True,  # Kiểm tra connection trước khi dùng
}

# Khởi tạo database
db.init_app(app)

# Tạo bảng (nếu chưa có)
with app.app_context():
    db.create_all()
```

### B. Kiểm tra kết nối

#### Trên Replit:

```bash
python -c "from database import db; from main import app; app.app_context().push(); db.create_all(); print('✅ Database connected successfully!')"
```

#### Trên Local:

```bash
# Với PostgreSQL
python -c "from database import db; from main import app; app.app_context().push(); db.create_all(); print('✅ Database connected successfully!')"
```

**Kết quả thành công:**
```
✅ Database connected successfully!
```

---

## 6. TROUBLESHOOTING (XỬ LÝ LỖI)

### Lỗi: "Could not connect to database"

**Nguyên nhân:** PostgreSQL chưa chạy hoặc cấu hình sai

**Giải pháp:**

**Windows:**
```cmd
# Kiểm tra service PostgreSQL
services.msc
# Tìm "postgresql" và start nếu đang stop
```

**macOS:**
```bash
# Kiểm tra PostgreSQL status
brew services list
# Start nếu cần
brew services start postgresql@15
```

**Linux:**
```bash
# Kiểm tra status
sudo systemctl status postgresql
# Start nếu cần
sudo systemctl start postgresql
```

### Lỗi: "Database 'equipment_maintenance' does not exist"

**Giải pháp:**
```bash
# Tạo database
createdb equipment_maintenance

# Hoặc qua psql
psql -U postgres -c "CREATE DATABASE equipment_maintenance;"
```

### Lỗi: "password authentication failed"

**Nguyên nhân:** Mật khẩu trong DATABASE_URL không đúng

**Giải pháp:**
1. Kiểm tra file `.env`
2. Đảm bảo mật khẩu trong `DATABASE_URL` đúng với mật khẩu PostgreSQL

```env
# Ví dụ đúng
DATABASE_URL=postgresql://postgres:postgres123@localhost:5432/equipment_maintenance
#                                    ^^^^^^^^^^^
#                                    Password phải đúng
```

### Lỗi: "Connection timeout"

**Nguyên nhân:** 
- Trên Replit: Database sleep sau 5 phút không dùng
- Trên Local: Firewall chặn port 5432

**Giải pháp:**
- **Replit:** Đợi vài giây, database sẽ tự wake up
- **Local:** Kiểm tra firewall cho phép port 5432

---

## 7. LƯU Ý QUAN TRỌNG

### Trên Replit:

✅ **Ưu điểm:**
- Tự động cấu hình
- Không cần cài đặt
- Có connection pooling sẵn
- Tự động backup

⚠️ **Lưu ý:**
- Database sleep sau 5 phút không query
- Lần đầu kết nối sau khi sleep mất vài giây
- Dùng connection pooling để tối ưu performance

### Trên Local:

✅ **Ưu điểm:**
- Toàn quyền kiểm soát
- Không giới hạn dung lượng
- Tốc độ nhanh (không qua mạng)

⚠️ **Lưu ý:**
- Phải tự quản lý backup
- Cần cài đặt và cấu hình thủ công
- Cần bảo mật kết nối

---

## 8. BACKUP VÀ RESTORE

### A. Backup Database

**Trên Replit:**
```bash
# Export toàn bộ database
pg_dump $DATABASE_URL > backup.sql

# Export chỉ dữ liệu (không schema)
pg_dump $DATABASE_URL --data-only > data_backup.sql
```

**Trên Local:**
```bash
# Backup toàn bộ
pg_dump -U postgres equipment_maintenance > backup.sql

# Backup chỉ dữ liệu
pg_dump -U postgres equipment_maintenance --data-only > data_backup.sql
```

### B. Restore Database

**Trên Replit:**
```bash
# Restore từ file backup
psql $DATABASE_URL < backup.sql
```

**Trên Local:**
```bash
# Restore từ file backup
psql -U postgres equipment_maintenance < backup.sql
```

---

## 9. TÀI LIỆU THAM KHẢO

- **PostgreSQL Official Docs:** https://www.postgresql.org/docs/
- **Replit Database Docs:** https://docs.replit.com/hosting/databases/postgresql
- **SQLAlchemy Docs:** https://docs.sqlalchemy.org/
- **Flask-SQLAlchemy Docs:** https://flask-sqlalchemy.palletsprojects.com/

---

## 🎉 HOÀN TẤT!

Database đã sẵn sàng. Giờ bạn có thể:

1. ✅ Chạy ứng dụng: `python main.py`
2. ✅ Truy cập: `http://localhost:5000` (local) hoặc Replit webview
3. ✅ Đăng nhập với tài khoản mẫu
4. ✅ Bắt đầu sử dụng hệ thống!

**Chúc bạn thành công!** 🚀
