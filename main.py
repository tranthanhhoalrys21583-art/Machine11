import os
from flask import Flask, render_template, request, redirect, url_for, flash
from datetime import datetime
import pytz
from database import db
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from functools import wraps
import qrcode
from io import BytesIO

# Cấu hình múi giờ GMT+7
TIMEZONE = pytz.timezone('Asia/Ho_Chi_Minh')


def convert_to_local_time(dt):
    """Chuyển đổi datetime về múi giờ GMT+7 để hiển thị"""
    if dt is None:
        return None
    if dt.tzinfo is None:
        # Nếu datetime không có timezone, giả định là UTC
        dt = pytz.UTC.localize(dt)
    return dt.astimezone(TIMEZONE)


# create the app
app = Flask(__name__)
# Force UTF-8 for the entire application
app.config['PREFERRED_URL_SCHEME'] = 'https'
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1,
                        x_host=1)  # needed for url_for to generate with https
# setup a secret key, required by sessions
# setup a secret key, required by sessions
app.secret_key = os.environ.get("SESSION_SECRET") or "a secret key"
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL")
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_recycle": 300,
    "pool_pre_ping": True,
}
# Force UTF-8 encoding for all responses
app.config['JSON_AS_ASCII'] = False
# initialize the app with the extension
db.init_app(app)

# Import models after app initialization but before routes
import models  # noqa: F401

with app.app_context():
    db.create_all()

# Cấu hình Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Vui lòng đăng nhập để tiếp tục.'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id):
    """Load user by ID for Flask-Login"""
    return models.User.query.get(int(user_id))


# Force UTF-8 encoding for all responses
@app.after_request
def after_request(response):
    """Ensure UTF-8 encoding in response headers"""
    if response.content_type and 'text/html' in response.content_type:
        response.headers['Content-Type'] = 'text/html; charset=utf-8'
    return response


@app.errorhandler(400)
def handle_bad_request(e):
    """Handle SSL handshake errors and other 400 errors"""
    # Bỏ qua SSL handshake errors
    return '', 400


# Decorator để kiểm tra admin
def admin_required(f):

    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Vui lòng đăng nhập để tiếp tục.', 'warning')
            return redirect(url_for('login'))
        if not current_user.is_admin():
            flash('Bạn không có quyền truy cập trang này.', 'error')
            return redirect(url_for('index'))
        return f(*args, **kwargs)

    return decorated_function


# Thêm filter cho template để chuyển đổi timezone
@app.template_filter('local_time')
def local_time_filter(dt):
    """Template filter để chuyển đổi datetime về múi giờ local"""
    return convert_to_local_time(dt)


@app.template_filter('strftime')
def strftime_filter(dt, format='%Y-%m-%d %H:%M:%S'):
    """Template filter để format datetime"""
    if dt is None:
        return ''
    return dt.strftime(format)


def generate_qr_code(equipment_code, equipment_id=None):
    """Tạo QR code cho thiết bị chứa đường dẫn web đến trang kiểm tra"""
    try:
        import re
        from flask import request

        # Sanitize equipment_code để tránh path traversal
        safe_code = re.sub(r'[^A-Za-z0-9._-]', '_', equipment_code)
        safe_code = os.path.basename(safe_code)

        # Tạo URL đầy đủ đến trang kiểm tra thiết bị
        if equipment_id:
            # Sử dụng equipment_id để tạo URL kiểm tra
            inspection_url = f"https://{request.host}/inspection/{equipment_id}"
        else:
            # Fallback: tìm thiết bị theo mã để lấy ID
            equipment = models.Equipment.query.filter_by(code=equipment_code).first()
            if equipment:
                inspection_url = f"https://{request.host}/inspection/{equipment.id}"
            else:
                # Nếu không tìm thấy thiết bị, trả về None
                print(f"Equipment not found for code: {equipment_code}")
                return None

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(inspection_url)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")

        filename = f"{safe_code}.png"
        filepath = os.path.join('static', 'qrcodes', filename)

        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        img.save(filepath)

        print(f"Generated QR code for {equipment_code} -> {inspection_url}")
        return f"/static/qrcodes/{filename}"
    except Exception as e:
        print(f"Error generating QR code for {equipment_code}: {e}")
        return None


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Trang đăng nhập"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        if not username or not password:
            flash('Vui lòng nhập tên đăng nhập và mật khẩu.', 'error')
            return render_template('login.html')

        user = models.User.query.filter_by(username=username).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('Tài khoản của bạn đã bị vô hiệu hóa.', 'error')
                return render_template('login.html')

            login_user(user)
            next_page = request.args.get('next')
            flash(f'Xin chào {user.full_name or user.username}!', 'success')
            return redirect(next_page or url_for('index'))
        else:
            flash('Tên đăng nhập hoặc mật khẩu không đúng.', 'error')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """Đăng xuất"""
    logout_user()
    flash('Bạn đã đăng xuất thành công.', 'info')
    return redirect(url_for('login'))


@app.route('/')
@login_required
def index():
    """Trang chủ - Hiển thị bảng tất cả các máy với phân trang và tìm kiếm"""
    # Lấy số trang từ URL, mặc định là trang 1
    page = request.args.get('page', 1, type=int)
    per_page = 25  # 25 bản ghi mỗi trang

    # Lấy tham số tìm kiếm
    search_name = request.args.get('search_name', '').strip()
    search_machine_type = request.args.get('search_machine_type', '').strip()

    # Bắt đầu với query cơ bản - chỉ lấy thiết bị đã được phân loại
    query = models.Equipment.query.filter(models.Equipment.machine_type_id.isnot(None))

    # Nếu không phải admin, chỉ hiển thị thiết bị của bộ phận
    if not current_user.is_admin():
        if current_user.department_id:
            # User thường chỉ thấy thiết bị đã được phân loại của bộ phận mình
            query = query.filter_by(department_id=current_user.department_id)
        else:
            # User không có bộ phận, không thấy thiết bị nào
            query = query.filter_by(id=-1)

    # Tìm kiếm theo tên máy
    if search_name:
        query = query.filter(
            db.or_(models.Equipment.name.ilike(f'%{search_name}%'),
                   models.Equipment.code.ilike(f'%{search_name}%')))

    # Tìm kiếm theo loại máy
    if search_machine_type:
        try:
            machine_type_id = int(search_machine_type)
            query = query.filter(
                models.Equipment.machine_type_id == machine_type_id)
        except ValueError:
            pass

    # Lấy danh sách thiết bị với phân trang
    equipments_pagination = query.order_by(models.Equipment.code).paginate(
        page=page, per_page=per_page, error_out=False)

    # Lấy lần kiểm tra gần nhất cho mỗi thiết bị
    equipment_last_inspection = {}
    for equipment in equipments_pagination.items:
        last_record = models.InspectionRecord.query.filter_by(
            equipment_id=equipment.id).order_by(
                models.InspectionRecord.inspection_date.desc()).first()

        equipment_last_inspection[
            equipment.
            id] = last_record.inspection_date if last_record else None

    # Lấy loại máy theo phân quyền cho dropdown
    machine_types_query = models.MachineType.query
    if not current_user.is_admin():
        if current_user.department_id:
            # User thường chỉ thấy loại máy của bộ phận mình + loại máy global
            machine_types_query = machine_types_query.filter(
                db.or_(
                    models.MachineType.department_id == current_user.department_id,
                    models.MachineType.department_id.is_(None)
                )
            )
        else:
            # User không có bộ phận chỉ thấy loại máy global
            machine_types_query = machine_types_query.filter(models.MachineType.department_id.is_(None))

    machine_types = machine_types_query.order_by(models.MachineType.name).all()

    return render_template('index.html',
                           equipments_pagination=equipments_pagination,
                           equipment_last_inspection=equipment_last_inspection,
                           machine_types=machine_types,
                           search_name=search_name,
                           search_machine_type=search_machine_type)


@app.route('/inspection/<int:equipment_id>')
@login_required
def inspection_form(equipment_id):
    """Form kiểm tra bảo dưỡng cho thiết bị được chọn"""
    equipment = models.Equipment.query.get_or_404(equipment_id)

    # Kiểm tra quyền truy cập
    if not current_user.is_admin():
        if not current_user.department_id or equipment.department_id != current_user.department_id:
            flash('Bạn không có quyền kiểm tra thiết bị này.', 'error')
            return redirect(url_for('index'))

    # Lấy tiêu chuẩn kiểm tra: global + tiêu chuẩn của loại máy
    criteria = []

    # Thêm tiêu chuẩn global
    global_criteria = models.InspectionCriteria.query.filter_by(
        is_global=True).order_by(models.InspectionCriteria.order).all()
    criteria.extend(global_criteria)

    # Thêm tiêu chuẩn của loại máy cụ thể
    if equipment.machine_type:
        machine_criteria = equipment.machine_type.criteria.order_by(
            models.InspectionCriteria.order).all()
        criteria.extend(machine_criteria)

    # Sắp xếp lại theo order
    criteria = sorted(criteria, key=lambda c: c.order)

    return render_template('inspection.html',
                           equipment=equipment,
                           criteria=criteria)


@app.route('/submit_inspection', methods=['POST'])
@login_required
def submit_inspection():
    """Xử lý submit form kiểm tra"""
    equipment_id = request.form.get('equipment_id')

    if not equipment_id:
        flash('Lỗi: Không tìm thấy thông tin thiết bị', 'error')
        return redirect(url_for('index'))

    try:
        equipment_id = int(equipment_id)
        # Verify equipment exists
        equipment = models.Equipment.query.get(equipment_id)
        if not equipment:
            flash('Lỗi: Thiết bị không tồn tại', 'error')
            return redirect(url_for('index'))
    except ValueError:
        flash('Lỗi: ID thiết bị không hợp lệ', 'error')
        return redirect(url_for('index'))

    # Kiểm tra quyền truy cập
    if not current_user.is_admin():
        if not current_user.department_id or equipment.department_id != current_user.department_id:
            flash('Bạn không có quyền kiểm tra thiết bị này.', 'error')
            return redirect(url_for('index'))

    # Tạo record kiểm tra mới
    inspection_record = models.InspectionRecord()
    inspection_record.equipment_id = equipment_id
    inspection_record.inspection_date = datetime.now(TIMEZONE)
    inspection_record.inspector_name = request.form.get('inspector_name', '')
    db.session.add(inspection_record)
    db.session.flush()  # To get the ID

    # Lấy mã thiết bị từ form
    equipment_code_input = request.form.get('equipment_code_input', '')

    # Lưu từng tiêu chí đánh giá - lấy từ evaluation_before hoặc evaluation_after
    criteria_ids = [
        key.split('_', 2)[2] for key in request.form.keys()
        if key.startswith('evaluation_before_')
    ]

    for criteria_id in criteria_ids:
        try:
            criteria_id = int(criteria_id)
        except ValueError:
            continue
        result = models.InspectionResult()
        result.record_id = inspection_record.id
        result.criteria_id = criteria_id
        result.equipment_code = equipment_code_input
        result.actual_issue = request.form.get(f'actual_issue_{criteria_id}',
                                               '')
        result.root_cause = request.form.get(f'root_cause_{criteria_id}', '')
        result.countermeasure = request.form.get(
            f'countermeasure_{criteria_id}', '')
        result.responsible_person = request.form.get(
            f'responsible_person_{criteria_id}', '')
        deadline_str = request.form.get(
            f'countermeasure_deadline_{criteria_id}')
        result.countermeasure_deadline = datetime.strptime(
            deadline_str, '%Y-%m-%d').date() if deadline_str else None
        result.evaluation_before = request.form.get(
            f'evaluation_before_{criteria_id}') == 'ok'

        # Handle evaluation_after - can be None if not provided
        evaluation_after_value = request.form.get(
            f'evaluation_after_{criteria_id}')
        if evaluation_after_value == 'ok':
            result.evaluation_after = True
        elif evaluation_after_value == 'ng':
            result.evaluation_after = False
        else:
            result.evaluation_after = None
        db.session.add(result)

    try:
        db.session.commit()
        flash('Đã lưu kết quả kiểm tra thành công!', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Lỗi khi lưu dữ liệu. Vui lòng thử lại!', 'error')
        print(f"Database error: {e}")  # For debugging

    return redirect(url_for('index'))


@app.route('/history')
@login_required
def inspection_history():
    """Lịch sử kiểm tra với tìm kiếm"""
    from datetime import datetime as dt

    # Lấy tham số tìm kiếm
    equipment_code = request.args.get('equipment_code', '').strip()
    start_date = request.args.get('start_date', '').strip()
    end_date = request.args.get('end_date', '').strip()

    # Bắt đầu với query cơ bản
    query = models.InspectionRecord.query.join(models.Equipment)

    # Lọc theo phân quyền - nếu không phải admin, chỉ hiển thị thiết bị của bộ phận
    if not current_user.is_admin():
        if current_user.department_id:
            query = query.filter(
                models.Equipment.department_id == current_user.department_id)
        else:
            # User không có bộ phận, không thấy gì
            query = query.filter(models.Equipment.id == -1)

    # Tìm kiếm theo mã thiết bị
    if equipment_code:
        query = query.filter(
            models.Equipment.code.ilike(f'%{equipment_code}%'))

    # Tìm kiếm theo khoảng ngày
    if start_date:
        try:
            start_dt = dt.strptime(start_date, '%Y-%m-%d')
            query = query.filter(
                models.InspectionRecord.inspection_date >= start_dt)
        except ValueError:
            flash('Ngày bắt đầu không hợp lệ!', 'error')

    if end_date:
        try:
            end_dt = dt.strptime(end_date, '%Y-%m-%d')
            # Thêm 23:59:59 để bao gồm cả ngày end_date
            end_dt = end_dt.replace(hour=23, minute=59, second=59)
            query = query.filter(
                models.InspectionRecord.inspection_date <= end_dt)
        except ValueError:
            flash('Ngày kết thúc không hợp lệ!', 'error')

    # Sắp xếp và lấy kết quả
    records = query.order_by(
        models.InspectionRecord.inspection_date.desc()).all()

    # Thống kê cho hiển thị
    total_records = len(records)

    return render_template('history.html',
                           records=records,
                           total_records=total_records,
                           equipment_code=equipment_code,
                           start_date=start_date,
                           end_date=end_date)


@app.route('/inspection_results')
@login_required
def inspection_results():
    """Hiển thị tất cả kết quả kiểm tra chi tiết"""
    query = models.InspectionResult.query.join(models.InspectionRecord).join(
        models.Equipment).join(models.InspectionCriteria)

    # Lọc theo phân quyền - nếu không phải admin, chỉ hiển thị thiết bị của bộ phận
    if not current_user.is_admin():
        if current_user.department_id:
            query = query.filter(
                models.Equipment.department_id == current_user.department_id)
        else:
            query = query.filter(models.Equipment.id == -1)

    results = query.order_by(
        models.InspectionRecord.inspection_date.desc()).all()
    return render_template('inspection_results.html', results=results)


@app.route('/export_excel')
@login_required
def export_excel():
    """Xuất kết quả kiểm tra ra file Excel"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    from openpyxl.worksheet.worksheet import Worksheet
    from flask import make_response
    import io

    # Lấy dữ liệu
    query = models.InspectionResult.query.join(models.InspectionRecord).join(
        models.Equipment).join(models.InspectionCriteria)

    # Lọc theo phân quyền - nếu không phải admin, chỉ xuất thiết bị của bộ phận
    if not current_user.is_admin():
        if current_user.department_id:
            query = query.filter(
                models.Equipment.department_id == current_user.department_id)
        else:
            query = query.filter(models.Equipment.id == -1)

    results = query.order_by(
        models.InspectionRecord.inspection_date.desc()).all()

    # Tạo workbook và worksheet
    wb = Workbook()
    ws: Worksheet = wb.active  # type: ignore
    ws.title = "Kết quả kiểm tra"

    # Định dạng header
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092",
                              end_color="366092",
                              fill_type="solid")
    header_alignment = Alignment(horizontal="center",
                                 vertical="center",
                                 wrap_text=True)

    # Tạo headers
    headers = [
        "STT", "Mã thiết bị", "Tên thiết bị", "Hạng mục kiểm tra",
        "Tiêu chuẩn đánh giá", "Phương pháp kiểm tra",
        "Ghi chép thực tế vấn đề", "Đánh giá trước", "Nguyên nhân", "Đối sách",
        "Người thực hiện", "Thời gian thực hiện", "Đánh giá sau",
        "Ngày kiểm tra"
    ]

    # Thêm headers vào worksheet
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment

    # Thêm dữ liệu
    for row_idx, result in enumerate(results, 2):
        ws.cell(row=row_idx, column=1, value=str(row_idx - 1))
        ws.cell(row=row_idx, column=2, value=result.record.equipment.code)
        ws.cell(row=row_idx, column=3, value=result.record.equipment.name)
        ws.cell(row=row_idx, column=4, value=result.criteria.name)
        ws.cell(row=row_idx,
                column=5,
                value=result.criteria.evaluation_standard)
        ws.cell(row=row_idx, column=6, value=result.criteria.evaluation_method)
        ws.cell(row=row_idx, column=7, value=result.actual_issue or "")
        ws.cell(row=row_idx,
                column=8,
                value="OK" if result.evaluation_before else "NG")
        ws.cell(row=row_idx, column=9, value=result.root_cause or "")
        ws.cell(row=row_idx, column=10, value=result.countermeasure or "")
        ws.cell(row=row_idx, column=11, value=result.responsible_person or "")
        ws.cell(row=row_idx,
                column=12,
                value=result.countermeasure_deadline.strftime('%d/%m/%Y')
                if result.countermeasure_deadline else "")
        ws.cell(row=row_idx,
                column=13,
                value="OK" if result.evaluation_after == True else
                ("NG" if result.evaluation_after == False else ""))
        ws.cell(row=row_idx,
                column=14,
                value=result.record.inspection_date.strftime('%d/%m/%Y %H:%M'))

    # Tự động điều chỉnh độ rộng cột
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column].width = adjusted_width

    # Tạo response
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = make_response(output.getvalue())
    response.headers[
        'Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers[
        'Content-Disposition'] = f'attachment; filename=tat_ca_ket_qua_kiem_tra_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'

    return response


@app.route('/export_equipment_excel/<equipment_code>')
@login_required
def export_equipment_excel(equipment_code):
    """Xuất kết quả kiểm tra cho thiết bị cụ thể ra file Excel"""
    from openpyxl import Workbook
    from openpyxl.styles import Font, Alignment, PatternFill
    from openpyxl.worksheet.worksheet import Worksheet
    from flask import make_response
    import io

    # Tìm thiết bị
    equipment = models.Equipment.query.filter_by(code=equipment_code).first()
    if not equipment:
        flash(f'Không tìm thấy thiết bị có mã: {equipment_code}', 'error')
        return redirect(url_for('index'))

    # Kiểm tra quyền truy cập
    if not current_user.is_admin():
        if not current_user.department_id or equipment.department_id != current_user.department_id:
            flash('Bạn không có quyền truy cập thiết bị này.', 'error')
            return redirect(url_for('index'))

    # Lấy kết quả kiểm tra mới nhất của từng hạng mục cho thiết bị này (giống logic trong equipment_details)
    subquery = db.session.query(
        models.InspectionResult.criteria_id,
        db.func.max(models.InspectionRecord.inspection_date).label(
            'max_date')).join(models.InspectionRecord).filter(
                models.InspectionRecord.equipment_id == equipment.id).group_by(
                    models.InspectionResult.criteria_id).subquery()

    results = models.InspectionResult.query.join(models.InspectionRecord).join(
        models.InspectionCriteria).join(
            subquery,
            db.and_(
                models.InspectionResult.criteria_id == subquery.c.criteria_id,
                models.InspectionRecord.inspection_date == subquery.c.max_date)
        ).filter(
            models.InspectionRecord.equipment_id == equipment.id).order_by(
                models.InspectionCriteria.order).all()

    # Tạo workbook và worksheet cho tất cả kết quả
    wb = Workbook()
    ws: Worksheet = wb.active  # type: ignore
    ws.title = "Kết quả kiểm tra"

    # Định dạng header
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092",
                              end_color="366092",
                              fill_type="solid")
    header_alignment = Alignment(horizontal="center",
                                 vertical="center",
                                 wrap_text=True)

    # Tạo headers
    headers = [
        "STT", "Hạng mục kiểm tra", "Tiêu chuẩn đánh giá",
        "Phương pháp kiểm tra", "Ghi chép thực tế vấn đề", "Đánh giá trước",
        "Nguyên nhân", "Đối sách", "Người thực hiện", "Thời gian thực hiện",
        "Đánh giá sau"
    ]

    # Thêm headers vào worksheet
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment

    # Thêm dữ liệu
    for row_idx, result in enumerate(results, 2):
        ws.cell(row=row_idx, column=1, value=str(row_idx - 1))
        ws.cell(row=row_idx, column=2, value=result.criteria.name)
        ws.cell(row=row_idx,
                column=3,
                value=result.criteria.evaluation_standard)
        ws.cell(row=row_idx, column=4, value=result.criteria.evaluation_method)
        ws.cell(row=row_idx, column=5, value=result.actual_issue or "")
        ws.cell(row=row_idx,
                column=6,
                value="OK" if result.evaluation_before else "NG")
        ws.cell(row=row_idx, column=7, value=result.root_cause or "")
        ws.cell(row=row_idx, column=8, value=result.countermeasure or "")
        ws.cell(row=row_idx, column=9, value=result.responsible_person or "")
        ws.cell(row=row_idx,
                column=10,
                value=result.countermeasure_deadline.strftime('%d/%m/%Y')
                if result.countermeasure_deadline else "")
        ws.cell(row=row_idx,
                column=11,
                value="OK" if result.evaluation_after == True else
                ("NG" if result.evaluation_after == False else ""))

    # Tự động điều chỉnh độ rộng cột
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column].width = adjusted_width

    # Tạo response
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = make_response(output.getvalue())
    response.headers[
        'Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers[
        'Content-Disposition'] = f'attachment; filename=ket_qua_kiem_tra_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'

    return response

    # Tạo workbook và worksheet cho thiết bị cụ thể
    wb = Workbook()
    ws: Worksheet = wb.active  # type: ignore
    ws.title = f"Kiểm tra {equipment.code}"

    # Thêm thông tin thiết bị vào đầu file
    ws.cell(row=1, column=1, value="THÔNG TIN THIẾT BỊ")
    ws.cell(row=2, column=1, value="Mã thiết bị:")
    ws.cell(row=2, column=2, value=equipment.code)
    ws.cell(row=3, column=1, value="Tên thiết bị:")
    ws.cell(row=3, column=2, value=equipment.name)
    ws.cell(row=4, column=1, value="Chu kỳ bảo dưỡng:")
    ws.cell(row=4,
            column=2,
            value=equipment.maintenance_cycle or 'Chưa xác định')
    if results:
        ws.cell(row=5, column=1, value="Ngày kiểm tra:")
        ws.cell(
            row=5,
            column=2,
            value=results[0].record.inspection_date.strftime('%d/%m/%Y %H:%M'))

    # Định dạng header
    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="366092",
                              end_color="366092",
                              fill_type="solid")
    header_alignment = Alignment(horizontal="center",
                                 vertical="center",
                                 wrap_text=True)

    # Tạo headers (bắt đầu từ hàng 7)
    headers = [
        "STT", "Hạng mục kiểm tra", "Tiêu chuẩn đánh giá",
        "Phương pháp kiểm tra", "Ghi chép thực tế vấn đề", "Đánh giá trước",
        "Nguyên nhân", "Đối sách", "Người thực hiện", "Thời gian thực hiện",
        "Đánh giá sau"
    ]

    # Thêm headers vào worksheet
    for col, header in enumerate(headers, 1):
        cell = ws.cell(row=7, column=col, value=header)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = header_alignment

    # Thêm dữ liệu
    for row_idx, result in enumerate(results, 8):
        ws.cell(row=row_idx, column=1, value=str(row_idx - 7))
        ws.cell(row=row_idx, column=2, value=result.criteria.name)
        ws.cell(row=row_idx,
                column=3,
                value=result.criteria.evaluation_standard)
        ws.cell(row=row_idx, column=4, value=result.criteria.evaluation_method)
        ws.cell(row=row_idx, column=5, value=result.actual_issue or "")
        ws.cell(row=row_idx,
                column=6,
                value="OK" if result.evaluation_before else "NG")
        ws.cell(row=row_idx, column=7, value=result.root_cause or "")
        ws.cell(row=row_idx, column=8, value=result.countermeasure or "")
        ws.cell(row=row_idx, column=9, value=result.responsible_person or "")
        ws.cell(row=row_idx,
                column=10,
                value=result.countermeasure_deadline.strftime('%d/%m/%Y')
                if result.countermeasure_deadline else "")
        ws.cell(row=row_idx,
                column=11,
                value="OK" if result.evaluation_after == True else
                ("NG" if result.evaluation_after == False else ""))

    # Tự động điều chỉnh độ rộng cột
    for col in ws.columns:
        max_length = 0
        column = col[0].column_letter
        for cell in col:
            try:
                if len(str(cell.value)) > max_length:
                    max_length = len(str(cell.value))
            except:
                pass
        adjusted_width = min(max_length + 2, 50)
        ws.column_dimensions[column].width = adjusted_width

    # Tạo response
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    response = make_response(output.getvalue())
    response.headers[
        'Content-Type'] = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    response.headers[
        'Content-Disposition'] = f'attachment; filename=kiem_tra_{equipment.code}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'

    return response


@app.route('/add_criteria', methods=['GET', 'POST'])
@login_required
def add_criteria():
    """Thêm tiêu chuẩn kiểm tra mới"""
    if request.method == 'POST':
        try:
            criteria = models.InspectionCriteria()
            criteria.name = request.form.get('name', '').strip()
            criteria.evaluation_standard = request.form.get(
                'evaluation_standard', '').strip()
            criteria.evaluation_method = request.form.get(
                'evaluation_method', '').strip()
            order_value = request.form.get('order', '0').strip()
            criteria.order = int(order_value) if order_value else 0

            if not criteria.name or not criteria.evaluation_standard or not criteria.evaluation_method:
                flash('Vui lòng điền đầy đủ các trường bắt buộc!', 'error')
                machine_types = models.MachineType.query.order_by(
                    models.MachineType.name).all()
                return render_template('add_criteria.html',
                                       machine_types=machine_types)

            # Xử lý is_global
            is_global = request.form.get('is_global') == 'on'
            criteria.is_global = is_global

            db.session.add(criteria)
            db.session.flush()  # Để lấy ID

            # Nếu không phải global, gán machine types
            if not is_global:
                selected_machine_types = request.form.getlist('machine_types')
                for mt_id in selected_machine_types:
                    machine_type = models.MachineType.query.get(int(mt_id))
                    if machine_type:
                        criteria.machine_types.append(machine_type)

            db.session.commit()
            flash('Đã thêm hạng mục kiểm tra thành công!', 'success')
            return redirect(url_for('index'))

        except Exception as e:
            db.session.rollback()
            flash('Lỗi khi lưu dữ liệu. Vui lòng thử lại!', 'error')
            print(f"Database error: {e}")

    # GET request: hiển thị form
    # Lọc loại máy theo phân quyền
    machine_types_query = models.MachineType.query
    if not current_user.is_admin():
        if current_user.department_id:
            machine_types_query = machine_types_query.filter(
                db.or_(
                    models.MachineType.department_id == current_user.department_id,
                    models.MachineType.department_id.is_(None)
                )
            )
        else:
            machine_types_query = machine_types_query.filter(models.MachineType.department_id.is_(None))

    machine_types = machine_types_query.order_by(models.MachineType.name).all()
    return render_template('add_criteria.html', machine_types=machine_types)


@app.route('/comprehensive_management')
@login_required
def comprehensive_management():
    """Trang quản lý tổng hợp - loại máy và hạng mục kiểm tra"""
    return render_template('comprehensive_management.html')


@app.route('/api/equipment/all')
@login_required
def api_equipment_all():
    """API lấy tất cả thiết bị"""
    try:
        # Lọc theo phân quyền
        query = models.Equipment.query
        if not current_user.is_admin():
            if current_user.department_id:
                query = query.filter_by(
                    department_id=current_user.department_id)
            else:
                query = query.filter_by(id=-1)  # Không có quyền xem gì

        equipments = query.order_by(models.Equipment.code).all()

        results = []
        for equipment in equipments:
            results.append({
                'id':
                equipment.id,
                'code':
                equipment.code,
                'name':
                equipment.name,
                'machine_type':
                equipment.machine_type.name
                if equipment.machine_type else None,
                'maintenance_cycle':
                equipment.maintenance_cycle or 'Chưa xác định'
            })

        return {'success': True, 'equipments': results}
    except Exception as e:
        return {'success': False, 'message': f'Lỗi khi tải thiết bị: {str(e)}'}


@app.route('/api/equipment/by-machine-type/<int:machine_type_id>')
@login_required
def api_equipment_by_machine_type(machine_type_id):
    """API lấy thiết bị theo loại máy"""
    try:
        # Kiểm tra quyền truy cập loại máy
        machine_type = models.MachineType.query.get(machine_type_id)
        if not machine_type:
            return {'success': False, 'message': 'Loại máy không tồn tại!'}

        if not current_user.is_admin():
            if machine_type.department_id != current_user.department_id and machine_type.department_id is not None:
                return {'success': False, 'message': 'Bạn không có quyền xem thiết bị của loại máy này!'}

        # Lọc thiết bị theo loại máy và phân quyền
        query = models.Equipment.query.filter_by(machine_type_id=machine_type_id)
        if not current_user.is_admin():
            if current_user.department_id:
                query = query.filter_by(department_id=current_user.department_id)
            else:
                query = query.filter_by(id=-1)  # Không có quyền xem gì

        equipments = query.order_by(models.Equipment.code).all()

        results = []
        for equipment in equipments:
            results.append({
                'id': equipment.id,
                'code': equipment.code,
                'name': equipment.name,
                'machine_type': equipment.machine_type.name if equipment.machine_type else None,
                'maintenance_cycle': equipment.maintenance_cycle or 'Chưa xác định'
            })

        return {'success': True, 'equipments': results}
    except Exception as e:
        return {'success': False, 'message': f'Lỗi khi tải thiết bị theo loại máy: {str(e)}'}


@app.route('/api/external-equipment/all')
@login_required
def api_external_equipment_all():
    """API lấy tất cả thiết bị từ SQL Server database (ASTMB table)"""
    import pymssql

    try:
        # Thông tin kết nối SQL Server
        server = '192.168.20.201'
        database = 'VPIC1_NEW'
        username = 'sa'
        password = 'dsc@123'

        print(f"Đang kết nối SQL Server: {server}/{database}")

        # Kết nối đến SQL Server database với charset UTF-8
        conn = pymssql.connect(
            server=server,
            user=username,
            password=password,
            database=database,
            charset='UTF-8',  # Chỉ định charset UTF-8
            timeout=10,
            login_timeout=10
        )

        cursor = conn.cursor(as_dict=True)

        # Truy vấn dữ liệu từ bảng ASTMB: MB001 là mã máy, MB002 là tên máy
        cursor.execute("SELECT MB001, MB002 FROM ASTMB ORDER BY MB001")

        results = []
        row_count = 0
        for row in cursor:
            # Xử lý encoding cho dữ liệu từ SQL Server
            code = row['MB001'].strip() if row['MB001'] else ''
            name = row['MB002'].strip() if row['MB002'] else ''

            # Tạo ID duy nhất cho mỗi thiết bị từ SQL Server
            results.append({
                'id': row_count + 1,  # ID tạm thời
                'code': code,
                'name': name
            })
            row_count += 1

        cursor.close()
        conn.close()

        print(f"Đã tải {row_count} thiết bị từ bảng ASTMB")

        return {'success': True, 'external_equipments': results}
    except pymssql.Error as e:
        error_msg = f'Lỗi SQL Server: {str(e)}'
        print(error_msg)
        return {'success': False, 'message': error_msg}
    except Exception as e:
        error_msg = f'Lỗi: {str(e)}'
        print(error_msg)
        return {'success': False, 'message': error_msg}


@app.route('/api/machine-types/all')
@login_required
def api_get_all_machine_types():
    """API lấy loại máy theo phân quyền bộ phận"""
    try:
        query = models.MachineType.query

        # Lọc theo phân quyền
        if not current_user.is_admin():
            if current_user.department_id:
                # User thường chỉ thấy loại máy của bộ phận mình + loại máy global (department_id = None)
                query = query.filter(
                    db.or_(
                        models.MachineType.department_id == current_user.department_id,
                        models.MachineType.department_id.is_(None)
                    )
                )
            else:
                # User không có bộ phận chỉ thấy loại máy global
                query = query.filter(models.MachineType.department_id.is_(None))

        machine_types = query.order_by(models.MachineType.name).all()
        results = []
        for mt in machine_types:
            results.append({
                'id': mt.id,
                'code': mt.code,
                'name': mt.name,
                'maintenance_cycle': mt.maintenance_cycle or '',
                'description': mt.description or '',
                'department_name': mt.department.name if mt.department else 'Chung'
            })
        return {'success': True, 'machine_types': results}
    except Exception as e:
        return {'success': False, 'message': f'Lỗi khi tải loại máy: {str(e)}'}


@app.route('/api/user/current')
@login_required
def api_get_current_user():
    """API lấy thông tin user hiện tại"""
    try:
        user_info = {
            'id': current_user.id,
            'username': current_user.username,
            'full_name': current_user.full_name,
            'department_name': current_user.department.name if current_user.department else None,
            'is_admin': current_user.is_admin()
        }
        return {'success': True, 'user': user_info}
    except Exception as e:
        return {'success': False, 'message': f'Lỗi khi tải thông tin user: {str(e)}'}


@app.route('/api/machine-types', methods=['POST'])
@login_required
def api_create_machine_type():
    """API tạo loại máy mới"""
    try:
        data = request.get_json()

        # Kiểm tra mã đã tồn tại
        existing = models.MachineType.query.filter_by(
            code=data.get('code')).first()
        if existing:
            return {
                'success': False,
                'message': f'Mã loại máy "{data.get("code")}" đã tồn tại!'
            }

        # Tạo loại máy mới
        machine_type = models.MachineType()
        machine_type.code = data.get('code', '').strip()
        machine_type.name = data.get('name', '').strip()
        machine_type.maintenance_cycle = data.get('maintenance_cycle',
                                                  '').strip()
        machine_type.description = data.get('description', '').strip()

        # Gán bộ phận cho loại máy
        if current_user.is_admin():
            # Admin có thể tạo loại máy global (department_id = None) hoặc cho bộ phận cụ thể
            department_id = data.get('department_id')
            if department_id and department_id != '':
                machine_type.department_id = int(department_id)
            # Nếu không chọn department_id thì để None (global)
        else:
            # User thường tự động gán vào bộ phận của mình
            machine_type.department_id = current_user.department_id

        if not machine_type.code or not machine_type.name:
            return {
                'success': False,
                'message': 'Mã loại máy và tên loại máy là bắt buộc!'
            }

        db.session.add(machine_type)
        db.session.commit()

        return {
            'success': True,
            'message': 'Đã tạo loại máy thành công!',
            'machine_type_id': machine_type.id
        }
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': f'Lỗi khi tạo loại máy: {str(e)}'}


@app.route('/api/comprehensive-save', methods=['POST'])
@login_required
def api_comprehensive_save():
    """API lưu toàn bộ dữ liệu: loại máy + hạng mục + thiết bị + import từ external"""
    try:
        data = request.get_json()
        machine_type_data = data.get('machine_type', {})
        criteria_data = data.get('criteria', [])
        equipment_ids = data.get('equipments', [])
        external_equipment_ids = data.get('external_equipments', [])

        # Tạo hoặc cập nhật loại máy
        machine_type = models.MachineType.query.filter_by(
            code=machine_type_data.get('code')).first()

        if machine_type:
            # Kiểm tra quyền cập nhật loại máy hiện có
            if not current_user.is_admin():
                if machine_type.department_id != current_user.department_id and machine_type.department_id is not None:
                    return {
                        'success': False,
                        'message': 'Bạn không có quyền cập nhật loại máy này!'
                    }

            # Cập nhật loại máy hiện có
            machine_type.name = machine_type_data.get('name', '').strip()
            machine_type.maintenance_cycle = machine_type_data.get(
                'maintenance_cycle', '').strip()
            machine_type.description = machine_type_data.get(
                'description', '').strip()
        else:
            # Tạo loại máy mới
            machine_type = models.MachineType()
            machine_type.code = machine_type_data.get('code', '').strip()
            machine_type.name = machine_type_data.get('name', '').strip()
            machine_type.maintenance_cycle = machine_type_data.get(
                'maintenance_cycle', '').strip()
            machine_type.description = machine_type_data.get(
                'description', '').strip()

            # Gán bộ phận cho loại máy mới
            if not current_user.is_admin():
                machine_type.department_id = current_user.department_id
            # Admin có thể tạo loại máy global (department_id = None)

            db.session.add(machine_type)

        db.session.flush()  # Để lấy ID của machine_type

        # Tạo hạng mục kiểm tra
        for criteria_item in criteria_data:
            criteria = models.InspectionCriteria()
            criteria.name = criteria_item.get('name', '').strip()
            criteria.evaluation_standard = criteria_item.get(
                'evaluation_standard', '').strip()
            criteria.evaluation_method = criteria_item.get(
                'evaluation_method', '').strip()
            criteria.order = criteria_item.get('order', 0)
            criteria.is_global = False

            # Gán cho loại máy này
            criteria.machine_types.append(machine_type)

            db.session.add(criteria)

        # Bước 1: Lấy danh sách thiết bị hiện tại của loại máy này (theo phân quyền)
        current_equipments_query = models.Equipment.query.filter_by(machine_type_id=machine_type.id)
        if not current_user.is_admin():
            if current_user.department_id:
                current_equipments_query = current_equipments_query.filter_by(department_id=current_user.department_id)
            else:
                current_equipments_query = current_equipments_query.filter_by(id=-1)  # Không có quyền

        current_equipment_ids = [eq.id for eq in current_equipments_query.all()]

        # Bước 2: Thiết bị cần loại bỏ khỏi loại máy này (có trong DB nhưng không có trong danh sách mới)
        equipments_to_remove = set(current_equipment_ids) - set(equipment_ids)
        for equipment_id in equipments_to_remove:
            equipment = models.Equipment.query.get(equipment_id)
            if equipment:
                # Kiểm tra quyền trước khi loại bỏ
                if not current_user.is_admin():
                    if not current_user.department_id or equipment.department_id != current_user.department_id:
                        continue

                # Loại bỏ khỏi loại máy (thiết bị vẫn tồn tại nhưng không thuộc loại máy nào)
                equipment.machine_type_id = None
                equipment.maintenance_cycle = None

        # Bước 3: Thiết bị cần thêm vào loại máy này (có trong danh sách mới)
        for equipment_id in equipment_ids:
            equipment = models.Equipment.query.get(equipment_id)
            if equipment:
                # Kiểm tra quyền
                if not current_user.is_admin():
                    if not current_user.department_id or equipment.department_id != current_user.department_id:
                        continue

                # Thêm vào loại máy và cập nhật chu kỳ
                equipment.machine_type_id = machine_type.id
                equipment.maintenance_cycle = machine_type.maintenance_cycle

                # Tạo QR code cho thiết bị
                qr_path = generate_qr_code(equipment.code, equipment.id)
                if qr_path:
                    equipment.qr_code = qr_path

        # Import thiết bị từ SQL Server (dữ liệu gửi lên là mã máy)
        imported_count = 0
        updated_count = 0
        for equipment_code in external_equipment_ids:
            if not equipment_code:
                continue

            # Kiểm tra xem thiết bị đã tồn tại chưa
            existing_equipment = models.Equipment.query.filter_by(
                code=equipment_code).first()

            if existing_equipment:
                # Nếu thiết bị đã tồn tại, cập nhật machine_type và maintenance_cycle
                # Kiểm tra quyền
                if not current_user.is_admin():
                    if not current_user.department_id or existing_equipment.department_id != current_user.department_id:
                        continue

                existing_equipment.machine_type_id = machine_type.id
                existing_equipment.maintenance_cycle = machine_type.maintenance_cycle

                # Tạo QR code nếu chưa có
                if not existing_equipment.qr_code:
                    qr_path = generate_qr_code(existing_equipment.code, existing_equipment.id)
                    if qr_path:
                        existing_equipment.qr_code = qr_path

                updated_count += 1
            else:
                # Lấy thông tin từ SQL Server để tạo thiết bị mới
                import pyodbc
                try:
                    conn_str = (
                        f'DRIVER={{ODBC Driver 17 for SQL Server}};'
                        f'SERVER=192.168.20.201;'
                        f'DATABASE=VPIC1_NEW;'
                        f'UID=sa;'
                        f'PWD=dsc@123;'
                        f'CHARSET=UTF8;'
                    )
                    conn = pyodbc.connect(conn_str, timeout=5)
                    cursor = conn.cursor()
                    cursor.execute("SELECT MB001, MB002 FROM ASTMB WHERE MB001 = ?", (equipment_code,))
                    row = cursor.fetchone()
                    cursor.close()
                    conn.close()

                    if row:
                        # pyodbc tự động decode UTF-8 đúng cách
                        code = row.MB001.strip() if row.MB001 else equipment_code
                        name = row.MB002.strip() if row.MB002 else 'Thiết bị từ SQL Server'

                        # Tạo thiết bị mới
                        new_equipment = models.Equipment()
                        new_equipment.code = code
                        new_equipment.name = name
                        new_equipment.machine_type_id = machine_type.id
                        new_equipment.maintenance_cycle = machine_type.maintenance_cycle

                        # Gán bộ phận cho thiết bị mới
                        if not current_user.is_admin():
                            new_equipment.department_id = current_user.department_id
                        else:
                            if machine_type.department_id:
                                new_equipment.department_id = machine_type.department_id

                        db.session.add(new_equipment)
                        db.session.flush()

                        # Tạo QR code
                        qr_path = generate_qr_code(new_equipment.code, new_equipment.id)
                        if qr_path:
                            new_equipment.qr_code = qr_path

                        imported_count += 1
                except Exception as e:
                    print(f"Lỗi khi import thiết bị {equipment_code}: {str(e)}")
                    continue

        db.session.commit()

        success_message = 'Đã lưu toàn bộ dữ liệu thành công!'
        if imported_count > 0 or updated_count > 0:
            parts = []
            if imported_count > 0:
                parts.append(f'{imported_count} thiết bị mới')
            if updated_count > 0:
                parts.append(f'{updated_count} thiết bị đã cập nhật')
            success_message += f' ({", ".join(parts)})'

        return {
            'success': True,
            'message': success_message
        }

    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': f'Lỗi khi lưu dữ liệu: {str(e)}'}


@app.route('/add_equipment', methods=['GET', 'POST'])
@login_required
def add_equipment():
    """Thêm thiết bị mới"""
    if request.method == 'POST':
        try:
            equipment = models.Equipment()
            equipment.code = request.form.get('code', '').strip()
            equipment.name = request.form.get('name', '').strip()
            equipment.description = request.form.get('description', '').strip()
            equipment.maintenance_cycle = request.form.get(
                'maintenance_cycle', '').strip()

            machine_type_id = request.form.get('machine_type_id')
            if machine_type_id and machine_type_id != '':
                equipment.machine_type_id = int(machine_type_id)

            # Xử lý phân quyền bộ phận
            if current_user.is_admin():
                # Admin có thể chọn bộ phận hoặc để trống
                department_id = request.form.get('department_id')
                if department_id and department_id != '':
                    equipment.department_id = int(department_id)
            else:
                # User thường tự động gán vào bộ phận của mình
                if current_user.department_id:
                    equipment.department_id = current_user.department_id

            if not equipment.code or not equipment.name:
                flash('Vui lòng điền mã máy và tên máy!', 'error')
                machine_types = models.MachineType.query.order_by(
                    models.MachineType.name).all()
                departments = models.Department.query.order_by(
                    models.Department.name).all()
                return render_template('add_equipment.html',
                                       machine_types=machine_types,
                                       departments=departments)

            # Kiểm tra mã máy đã tồn tại chưa
            existing = models.Equipment.query.filter_by(
                code=equipment.code).first()
            if existing:
                flash(f'Mã máy "{equipment.code}" đã tồn tại!', 'error')
                machine_types = models.MachineType.query.order_by(
                    models.MachineType.name).all()
                departments = models.Department.query.order_by(
                    models.Department.name).all()
                return render_template('add_equipment.html',
                                       machine_types=machine_types,
                                       departments=departments)

            db.session.add(equipment)
            db.session.flush()  # Để lấy ID

            # Tạo QR code cho thiết bị mới với đường dẫn kiểm tra
            qr_path = generate_qr_code(equipment.code, equipment.id)
            if qr_path:
                equipment.qr_code = qr_path
            else:
                print(f"Failed to generate QR code for equipment: {equipment.code}")

            db.session.commit()
            flash('Đã thêm thiết bị thành công!', 'success')
            return redirect(url_for('index'))

        except Exception as e:
            db.session.rollback()
            flash('Lỗi khi lưu dữ liệu. Vui lòng thử lại!', 'error')
            print(f"Database error: {e}")

    # GET request: hiển thị form
    # Lọc loại máy theo phân quyền
    machine_types_query = models.MachineType.query
    if not current_user.is_admin():
        if current_user.department_id:
            machine_types_query = machine_types_query.filter(
                db.or_(
                    models.MachineType.department_id == current_user.department_id,
                    models.MachineType.department_id.is_(None)
                )
            )
        else:
            machine_types_query = machine_types_query.filter(models.MachineType.department_id.is_(None))

    machine_types = machine_types_query.order_by(models.MachineType.name).all()
    departments = models.Department.query.order_by(
        models.Department.name).all()
    return render_template('add_equipment.html',
                           machine_types=machine_types,
                           departments=departments)


@app.route('/api/equipment_search')
@login_required
def equipment_search():
    """API để tìm kiếm thiết bị cho dropdown"""
    query = request.args.get('q', '').strip()
    if not query or len(query) < 2:
        return {'results': []}

    equipments = models.Equipment.query.filter(
        models.Equipment.code.ilike(f'%{query}%')).limit(10).all()

    results = []
    for equipment in equipments:
        results.append({
            'id': equipment.id,
            'code': equipment.code,
            'name': equipment.name,
            'maintenance_cycle': equipment.maintenance_cycle or ''
        })

    return {'results': results}


@app.route('/api/criteria/<machine_type_selection>')
@login_required
def get_criteria_by_machine_type(machine_type_selection):
    """API để lấy tiêu chuẩn kiểm tra theo loại máy"""
    try:
        criteria = []

        if machine_type_selection == 'global':
            # Lấy tiêu chuẩn global
            criteria = models.InspectionCriteria.query.filter_by(
                is_global=True).order_by(
                    models.InspectionCriteria.order).all()
        else:
            # Lấy tiêu chuẩn theo loại máy cụ thể
            machine_type_id = int(machine_type_selection)
            machine_type = models.MachineType.query.get(machine_type_id)
            if machine_type:
                criteria = machine_type.criteria.order_by(
                    models.InspectionCriteria.order).all()

        results = []
        for criterion in criteria:
            results.append({
                'id': criterion.id,
                'name': criterion.name,
                'evaluation_standard': criterion.evaluation_standard,
                'evaluation_method': criterion.evaluation_method,
                'order': criterion.order
            })

        return {'success': True, 'criteria': results}
    except Exception as e:
        return {'success': False, 'message': f'Lỗi khi tải hạng mục: {str(e)}'}


@app.route('/api/criteria', methods=['POST'])
@login_required
def create_criteria():
    """API để tạo tiêu chuẩn kiểm tra mới"""
    try:
        data = request.get_json()

        criteria = models.InspectionCriteria()
        criteria.name = data.get('name', '').strip()
        criteria.evaluation_standard = data.get('evaluation_standard',
                                                '').strip()
        criteria.evaluation_method = data.get('evaluation_method', '').strip()
        criteria.order = int(data.get('order', 0))

        machine_type_selection = data.get('machine_type', '')

        if machine_type_selection == 'global':
            criteria.is_global = True
        else:
            criteria.is_global = False
            machine_type_id = int(machine_type_selection)
            machine_type = models.MachineType.query.get(machine_type_id)
            if machine_type:
                criteria.machine_types.append(machine_type)

        db.session.add(criteria)
        db.session.commit()

        return {'success': True, 'message': 'Đã thêm hạng mục thành công!'}
    except Exception as e:
        db.session.rollback()
        return {
            'success': False,
            'message': f'Lỗi khi thêm hạng mục: {str(e)}'
        }


@app.route('/api/criteria/<int:criteria_id>', methods=['PUT'])
@login_required
def update_criteria(criteria_id):
    """API để cập nhật tiêu chuẩn kiểm tra"""
    try:
        criteria = models.InspectionCriteria.query.get_or_404(criteria_id)
        data = request.get_json()

        criteria.name = data.get('name', '').strip()
        criteria.evaluation_standard = data.get('evaluation_standard',
                                                '').strip()
        criteria.evaluation_method = data.get('evaluation_method', '').strip()
        criteria.order = int(data.get('order', 0))

        db.session.commit()

        return {
            'success': True,
            'message': 'Đã cập nhật tiêu chuẩn thành công!'
        }
    except Exception as e:
        db.session.rollback()
        return {
            'success': False,
            'message': f'Lỗi khi cập nhật tiêu chuẩn: {str(e)}'
        }


@app.route('/api/criteria/<int:criteria_id>', methods=['DELETE'])
@login_required
def delete_criteria(criteria_id):
    """API để xóa tiêu chuẩn kiểm tra"""
    try:
        criteria = models.InspectionCriteria.query.get_or_404(criteria_id)

        # Kiểm tra xem tiêu chuẩn có đang được sử dụng không
        results_count = models.InspectionResult.query.filter_by(
            criteria_id=criteria_id).count()
        if results_count > 0:
            return {
                'success':
                False,
                'message':
                f'Không thể xóa tiêu chuẩn này vì đã có {results_count} kết quả kiểm tra liên quan!'
            }

        db.session.delete(criteria)
        db.session.commit()

        return {'success': True, 'message': 'Đã xóa tiêu chuẩn thành công!'}
    except Exception as e:
        db.session.rollback()
        return {
            'success': False,
            'message': f'Lỗi khi xóa tiêu chuẩn: {str(e)}'
        }


@app.route('/api/criteria-by-machine-type/<int:machine_type_id>')
@login_required
def get_criteria_by_machine_type_and_department(machine_type_id):
    """API để lấy hạng mục kiểm tra theo loại máy và bộ phận"""
    try:
        machine_type = models.MachineType.query.get_or_404(machine_type_id)

        # Kiểm tra quyền truy cập
        if not current_user.is_admin():
            if machine_type.department_id != current_user.department_id and machine_type.department_id is not None:
                return {
                    'success': False,
                    'message': 'Bạn không có quyền xem hạng mục của loại máy này!'
                }

        # Lấy hạng mục kiểm tra của loại máy này
        criteria = machine_type.criteria.order_by(models.InspectionCriteria.order).all()

        results = []
        for criterion in criteria:
            results.append({
                'id': criterion.id,
                'name': criterion.name,
                'evaluation_standard': criterion.evaluation_standard,
                'evaluation_method': criterion.evaluation_method,
                'order': criterion.order or 0
            })

        return {'success': True, 'criteria': results}
    except Exception as e:
        return {'success': False, 'message': f'Lỗi khi tải hạng mục: {str(e)}'}


@app.route('/api/criteria/<int:criteria_id>')
@login_required
def get_criteria_detail(criteria_id):
    """API để lấy chi tiết hạng mục kiểm tra"""
    try:
        criteria = models.InspectionCriteria.query.get_or_404(criteria_id)

        return {
            'success': True,
            'criteria': {
                'id': criteria.id,
                'name': criteria.name,
                'evaluation_standard': criteria.evaluation_standard,
                'evaluation_method': criteria.evaluation_method,
                'order': criteria.order or 0
            }
        }
    except Exception as e:
        return {'success': False, 'message': f'Lỗi khi tải hạng mục: {str(e)}'}


@app.route('/api/criteria-for-machine-type', methods=['POST'])
@login_required
def create_criteria_for_machine_type():
    """API để tạo hạng mục kiểm tra cho loại máy cụ thể"""
    try:
        data = request.get_json()

        machine_type_id = data.get('machine_type_id')
        if not machine_type_id:
            return {'success': False, 'message': 'Thiếu thông tin loại máy!'}

        machine_type = models.MachineType.query.get(machine_type_id)
        if not machine_type:
            return {'success': False, 'message': 'Loại máy không tồn tại!'}

        # Kiểm tra quyền
        if not current_user.is_admin():
            if machine_type.department_id != current_user.department_id and machine_type.department_id is not None:
                return {'success': False, 'message': 'Bạn không có quyền thêm hạng mục cho loại máy này!'}

        # Tạo hạng mục kiểm tra mới
        criteria = models.InspectionCriteria()
        criteria.name = data.get('name', '').strip()
        criteria.evaluation_standard = data.get('evaluation_standard', '').strip()
        criteria.evaluation_method = data.get('evaluation_method', '').strip()
        criteria.order = int(data.get('order', 0))
        criteria.is_global = False

        if not criteria.name or not criteria.evaluation_standard or not criteria.evaluation_method:
            return {'success': False, 'message': 'Vui lòng điền đầy đủ thông tin!'}

        # Gán cho loại máy
        criteria.machine_types.append(machine_type)

        db.session.add(criteria)
        db.session.commit()

        return {'success': True, 'message': 'Đã thêm hạng mục thành công!'}
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': f'Lỗi khi thêm hạng mục: {str(e)}'}


@app.route('/admin/regenerate-qr-codes')
@admin_required
def regenerate_all_qr_codes():
    """Tạo lại QR code cho tất cả thiết bị - chỉ admin"""
    try:
        equipments = models.Equipment.query.all()
        updated_count = 0

        for equipment in equipments:
            # Tạo lại QR code với URL đầy đủ đến trang kiểm tra
            qr_path = generate_qr_code(equipment.code, equipment.id)
            if qr_path:
                equipment.qr_code = qr_path
                updated_count += 1

        db.session.commit()
        flash(f'Đã cập nhật QR code cho {updated_count} thiết bị thành công!', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Lỗi khi cập nhật QR code: {str(e)}', 'error')

    return redirect(url_for('index'))


@app.route('/regenerate-qr-codes')
@login_required
def regenerate_qr_codes():
    """Tạo lại QR code cho thiết bị theo phân quyền"""
    try:
        # Lọc thiết bị theo phân quyền
        query = models.Equipment.query
        if not current_user.is_admin():
            if current_user.department_id:
                query = query.filter_by(department_id=current_user.department_id)
            else:
                query = query.filter_by(id=-1)  # Không có quyền

        equipments = query.all()
        updated_count = 0

        for equipment in equipments:
            # Tạo lại QR code với URL đầy đủ đến trang kiểm tra
            qr_path = generate_qr_code(equipment.code, equipment.id)
            if qr_path:
                equipment.qr_code = qr_path
                updated_count += 1

        db.session.commit()
        flash(f'Đã cập nhật QR code cho {updated_count} thiết bị thành công!', 'success')

    except Exception as e:
        db.session.rollback()
        flash(f'Lỗi khi cập nhật QR code: {str(e)}', 'error')

    return redirect(url_for('index'))


@app.route('/equipment_criteria/<equipment_code>')
@login_required
def equipment_criteria(equipment_code):
    """Hiển thị bảng tiêu chuẩn kiểm tra cho thiết bị"""
    equipment = models.Equipment.query.filter_by(code=equipment_code).first()
    if not equipment:
        flash(f'Không tìm thấy thiết bị có mã: {equipment_code}', 'error')
        return redirect(url_for('index'))

    # Kiểm tra quyền truy cập
    if not current_user.is_admin():
        if not current_user.department_id or equipment.department_id != current_user.department_id:
            flash('Bạn không có quyền truy cập thiết bị này.', 'error')
            return redirect(url_for('index'))

    # Lấy bản ghi kiểm tra gần nhất cho thiết bị này
    latest_record = models.InspectionRecord.query.filter_by(
        equipment_id=equipment.id).order_by(
            models.InspectionRecord.inspection_date.desc()).first()

    inspection_results = []
    if latest_record:
        # Lấy kết quả kiểm tra từ bản ghi gần nhất
        inspection_results = db.session.query(
            models.InspectionResult, models.InspectionCriteria,
            models.InspectionRecord).join(
                models.InspectionCriteria, models.InspectionResult.criteria_id
                == models.InspectionCriteria.id).join(
                    models.InspectionRecord, models.InspectionResult.record_id
                    == models.InspectionRecord.id).filter(
                        models.InspectionResult.record_id ==
                        latest_record.id).order_by(
                            models.InspectionCriteria.order).all()

    # Nếu chưa có kết quả kiểm tra, lấy tiêu chuẩn để hiển thị form trống
    if not inspection_results:
        criteria = []

        # Thêm tiêu chuẩn global
        global_criteria = models.InspectionCriteria.query.filter_by(
            is_global=True).order_by(models.InspectionCriteria.order).all()
        criteria.extend(global_criteria)

        # Thêm tiêu chuẩn của loại máy cụ thể
        if equipment.machine_type:
            machine_criteria = equipment.machine_type.criteria.order_by(
                models.InspectionCriteria.order).all()
            criteria.extend(machine_criteria)

        # Sắp xếp lại theo order
        criteria = sorted(criteria, key=lambda c: c.order)

        return render_template('equipment_criteria.html',
                               equipment=equipment,
                               criteria=criteria,
                               inspection_results=[])

    return render_template('equipment_criteria.html',
                           equipment=equipment,
                           criteria=[],
                           inspection_results=inspection_results)


@app.route('/equipment_details/<equipment_code>')
@login_required
def equipment_details(equipment_code):
    """Hiển thị kết quả kiểm tra chi tiết của thiết bị cụ thể"""
    equipment = models.Equipment.query.filter_by(code=equipment_code).first()
    if not equipment:
        flash(f'Không tìm thấy thiết bị có mã: {equipment_code}', 'error')
        return redirect(url_for('index'))

    # Kiểm tra quyền truy cập
    if not current_user.is_admin():
        if not current_user.department_id or equipment.department_id != current_user.department_id:
            flash('Bạn không có quyền truy cập thiết bị này.', 'error')
            return redirect(url_for('index'))

    # Lấy kết quả kiểm tra mới nhất của từng hạng mục cho thiết bị này
    # Sử dụng subquery để lấy ngày kiểm tra mới nhất cho từng criteria_id
    subquery = db.session.query(
        models.InspectionResult.criteria_id,
        db.func.max(models.InspectionRecord.inspection_date).label(
            'max_date')).join(models.InspectionRecord).filter(
                models.InspectionRecord.equipment_id == equipment.id).group_by(
                    models.InspectionResult.criteria_id).subquery()

    # Lấy kết quả kiểm tra với ngày mới nhất cho từng hạng mục
    results = models.InspectionResult.query.join(models.InspectionRecord).join(
        models.InspectionCriteria).join(
            subquery,
            db.and_(
                models.InspectionResult.criteria_id == subquery.c.criteria_id,
                models.InspectionRecord.inspection_date == subquery.c.max_date)
        ).filter(
            models.InspectionRecord.equipment_id == equipment.id).order_by(
                models.InspectionCriteria.order).all()

    return render_template('equipment_inspection_details.html',
                           equipment=equipment,
                           results=results)


@app.route('/admin/users')
@admin_required
def manage_users():
    """Quản lý người dùng - chỉ admin"""
    users = models.User.query.order_by(models.User.created_at.desc()).all()
    departments = models.Department.query.order_by(
        models.Department.name).all()
    return render_template('admin_users.html',
                           users=users,
                           departments=departments)


@app.route('/admin/users/create', methods=['GET', 'POST'])
@admin_required
def create_user():
    """Tạo tài khoản người dùng mới - chỉ admin"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        full_name = request.form.get('full_name', '').strip()
        role = request.form.get('role', 'user')
        department_id = request.form.get('department_id', '')

        # Validate
        if not username or not password:
            flash('Tên đăng nhập và mật khẩu là bắt buộc.', 'error')
            departments = models.Department.query.order_by(
                models.Department.name).all()
            return render_template('create_user.html', departments=departments)

        # Check if username exists
        existing_user = models.User.query.filter_by(username=username).first()
        if existing_user:
            flash('Tên đăng nhập đã tồn tại.', 'error')
            departments = models.Department.query.order_by(
                models.Department.name).all()
            return render_template('create_user.html', departments=departments)

        # Create user
        user = models.User()
        user.username = username
        user.set_password(password)
        user.full_name = full_name
        user.role = role
        user.department_id = int(department_id) if department_id else None

        db.session.add(user)
        db.session.commit()

        flash(f'Đã tạo tài khoản {username} thành công!', 'success')
        return redirect(url_for('manage_users'))

    departments = models.Department.query.order_by(
        models.Department.name).all()
    return render_template('create_user.html', departments=departments)


@app.route('/admin/departments')
@admin_required
def manage_departments():
    """Quản lý bộ phận - chỉ admin"""
    departments = models.Department.query.order_by(
        models.Department.name).all()
    return render_template('admin_departments.html', departments=departments)


@app.route('/admin/departments/create', methods=['GET', 'POST'])
@admin_required
def create_department():
    """Tạo bộ phận mới - chỉ admin"""
    if request.method == 'POST':
        code = request.form.get('code', '').strip()
        name = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()

        if not code or not name:
            flash('Mã bộ phận và tên bộ phận là bắt buộc.', 'error')
            return render_template('create_department.html')

        # Check if code exists
        existing_dept = models.Department.query.filter_by(code=code).first()
        if existing_dept:
            flash('Mã bộ phận đã tồn tại.', 'error')
            return render_template('create_department.html')

        # Create department
        dept = models.Department()
        dept.code = code
        dept.name = name
        dept.description = description

        db.session.add(dept)
        db.session.commit()

        flash(f'Đã tạo bộ phận {name} thành công!', 'success')
        return redirect(url_for('manage_departments'))

    return render_template('create_department.html')


@app.route('/admin/import-equipment')
@admin_required
def import_equipment():
    """Import thiết bị từ database ngoài - chỉ admin"""
    return render_template('import_equipment.html')


# Thêm route manage_criteria bị thiếu
@app.route('/manage/machine-types')
@login_required
def manage_machine_types():
    """Quản lý loại máy"""
    machine_types = models.MachineType.query.order_by(models.MachineType.name).all()
    return render_template('manage_machine_types.html', machine_types=machine_types)


@app.route('/manage/criteria')
@login_required
def manage_criteria():
    """Quản lý hạng mục kiểm tra"""
    machine_types = models.MachineType.query.order_by(models.MachineType.name).all()
    criteria = models.InspectionCriteria.query.order_by(models.InspectionCriteria.order).all()
    return render_template('manage_criteria.html', machine_types=machine_types, criteria=criteria)


@app.route('/api/machine-types/<int:machine_type_id>', methods=['PUT'])
@login_required
def update_machine_type(machine_type_id):
    """API cập nhật loại máy"""
    try:
        machine_type = models.MachineType.query.get_or_404(machine_type_id)
        data = request.get_json()

        # Kiểm tra mã có bị thay đổi và đã tồn tại chưa
        new_code = data.get('code', '').strip()
        if new_code != machine_type.code and models.MachineType.query.filter_by(code=new_code).first():
            return {
                'success': False,
                'message': f'Mã loại máy "{new_code}" đã tồn tại!'
            }

        machine_type.code = new_code
        machine_type.name = data.get('name', '').strip()
        machine_type.maintenance_cycle = data.get('maintenance_cycle',
                                                  '').strip()
        machine_type.description = data.get('description', '').strip()

        if not machine_type.code or not machine_type.name:
            return {
                'success': False,
                'message': 'Mã loại máy và tên loại máy là bắt buộc!'
            }

        db.session.commit()
        return {'success': True, 'message': 'Đã cập nhật loại máy thành công!'}
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': f'Lỗi khi cập nhật loại máy: {str(e)}'}


@app.route('/api/machine-types/<int:machine_type_id>', methods=['DELETE'])
@login_required
def delete_machine_type(machine_type_id):
    """API xóa loại máy"""
    try:
        machine_type = models.MachineType.query.get_or_404(machine_type_id)

        # Kiểm tra xem loại máy có đang được sử dụng bởi thiết bị nào không
        equipments_count = models.Equipment.query.filter_by(
            machine_type_id=machine_type_id).count()
        if equipments_count > 0:
            return {
                'success':
                False,
                'message':
                f'Không thể xóa loại máy này vì có {equipments_count} thiết bị đang sử dụng!'
            }

        # Kiểm tra xem loại máy có đang được sử dụng bởi hạng mục kiểm tra nào không
        criteria_count = models.InspectionCriteria.query.filter(
            models.InspectionCriteria.machine_types.any(
                id=machine_type_id)).count()
        if criteria_count > 0:
            return {
                'success':
                False,
                'message':
                f'Không thể xóa loại máy này vì có {criteria_count} hạng mục kiểm tra đang liên kết!'
            }

        db.session.delete(machine_type)
        db.session.commit()
        return {'success': True, 'message': 'Đã xóa loại máy thành công!'}
    except Exception as e:
        db.session.rollback()
        return {'success': False, 'message': f'Lỗi khi xóa loại máy: {str(e)}'}


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)