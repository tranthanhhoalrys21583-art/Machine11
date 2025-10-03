from database import db
from datetime import datetime, timezone, timedelta
from flask_login import UserMixin
# from werkzeug.security import generate_password_hash, check_password_hash


def get_current_time():
    """Returns the current time in GMT+7 (Asia/Ho_Chi_Minh)"""
    return datetime.now(timezone(timedelta(hours=7)))


# Bảng quan hệ many-to-many giữa InspectionCriteria và MachineType
criteria_machine_types = db.Table('inspection_criteria_machine_types',
    db.Column('criteria_id', db.Integer, db.ForeignKey('inspection_criteria.id'), primary_key=True),
    db.Column('machine_type_id', db.Integer, db.ForeignKey('machine_type.id'), primary_key=True)
)


class User(UserMixin, db.Model):
    """Bảng người dùng - quản lý tài khoản và phân quyền"""
    __tablename__ = 'user'

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, nullable=False)
    password = db.Column(db.String(256), nullable=False)  # Đổi từ password_hash thành password
    full_name = db.Column(db.String(100))
    role = db.Column(db.String(20), default='user')  # 'admin' hoặc 'user'
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=get_current_time)

    def set_password(self, password):
        """Lưu mật khẩu dưới dạng chuỗi thường"""
        self.password = password

    def check_password(self, password):
        """Kiểm tra mật khẩu"""
        return self.password == password

    def is_admin(self):
        """Kiểm tra xem user có phải admin không"""
        return self.role == 'admin'


class Department(db.Model):
    """Bảng bộ phận - quản lý các bộ phận trong công ty"""
    __tablename__ = 'department'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=get_current_time)

    # Relationships
    users = db.relationship('User', backref='department', lazy=True)
    equipments = db.relationship('Equipment', backref='department', lazy=True)


class MachineType(db.Model):
    """Bảng loại máy móc thiết bị"""
    __tablename__ = 'machine_type'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    maintenance_cycle = db.Column(db.String(100))  # Chu kỳ kiểm tra bảo dưỡng
    general_content = db.Column(db.Text)  # Nội dung tổng quát
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=True)  # Bộ phận tạo loại máy
    created_at = db.Column(db.DateTime, default=get_current_time)

    # Relationships
    equipments = db.relationship('Equipment', backref='machine_type', lazy=True)
    department = db.relationship('Department', backref='machine_types', lazy=True)


class Equipment(db.Model):
    """Bảng máy móc thiết bị"""
    __tablename__ = 'equipment'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Unicode(200), nullable=False)
    code = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(100))
    maintenance_cycle = db.Column(db.String(100))  # Chu kỳ kiểm tra bảo dưỡng
    machine_group = db.Column(db.String(100))  # Nhóm máy cũ - sẽ được thay thế bởi machine_type_id
    machine_type_id = db.Column(db.Integer, db.ForeignKey('machine_type.id'), nullable=True)  # Khóa ngoại đến MachineType
    department_id = db.Column(db.Integer, db.ForeignKey('department.id'), nullable=True)  # Bộ phận quản lý thiết bị
    qr_code = db.Column(db.String(500))  # Đường dẫn file QR code
    created_at = db.Column(db.DateTime, default=get_current_time)

    # Relationships
    inspection_records = db.relationship('InspectionRecord', backref='equipment', lazy=True)


# InspectionCategory model removed - không được sử dụng trong logic ứng dụng


class InspectionCriteria(db.Model):
    """Bảng tiêu chuẩn đánh giá"""
    __tablename__ = 'inspection_criteria'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)  # Hạng mục kiểm tra
    evaluation_standard = db.Column(db.Text, nullable=False)  # Tiêu chuẩn đánh giá
    evaluation_method = db.Column(db.Text, nullable=False)  # Phương pháp kiểm tra bảo dưỡng
    machine_group = db.Column(db.String(100))  # Nhóm máy cũ - sẽ được thay thế bởi machine_types
    is_global = db.Column(db.Boolean, default=False)  # Tiêu chuẩn áp dụng cho tất cả loại máy
    order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=get_current_time)

    # Relationships
    results = db.relationship('InspectionResult', backref='criteria', lazy=True)
    machine_types = db.relationship('MachineType', secondary=criteria_machine_types, backref=db.backref('criteria', lazy='dynamic'))


class InspectionRecord(db.Model):
    """Bảng bản ghi kiểm tra"""
    __tablename__ = 'inspection_record'

    id = db.Column(db.Integer, primary_key=True)
    equipment_id = db.Column(db.Integer, db.ForeignKey('equipment.id'), nullable=False)
    inspection_date = db.Column(db.DateTime, nullable=False, default=get_current_time)
    inspector_name = db.Column(db.String(100))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=get_current_time)

    # Relationships
    results = db.relationship('InspectionResult', backref='record', lazy=True)


class InspectionResult(db.Model):
    """Bảng kết quả đánh giá từng tiêu chí"""
    __tablename__ = 'inspection_result'

    id = db.Column(db.Integer, primary_key=True)
    record_id = db.Column(db.Integer, db.ForeignKey('inspection_record.id'), nullable=False)
    criteria_id = db.Column(db.Integer, db.ForeignKey('inspection_criteria.id'), nullable=False)
    equipment_code = db.Column(db.String(100))  # Mã thiết bị
    actual_issue = db.Column(db.Text)  # Ghi chép thực tế vấn đề
    root_cause = db.Column(db.Text)    # Nguyên nhân
    countermeasure = db.Column(db.Text)  # Đối sách
    responsible_person = db.Column(db.String(100))  # Bộ người thực hiện
    countermeasure_deadline = db.Column(db.Date)  # Thời gian thực hiện đối sách
    evaluation_before = db.Column(db.Boolean)  # Đánh giá trước khi thực hiện đối sách
    evaluation_after = db.Column(db.Boolean)   # Đánh giá sau khi thực hiện đối sách
    created_at = db.Column(db.DateTime, default=get_current_time)


class ExternalEquipment(db.Model):
    """Bảng thiết bị bên ngoài"""
    __tablename__ = 'external_equipment'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)  # Mã máy
    name = db.Column(db.String(200), nullable=False)  # Tên máy
    created_at = db.Column(db.DateTime, default=get_current_time)