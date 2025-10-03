
#!/usr/bin/env python3
"""Script để thêm thêm dữ liệu mẫu vào các bảng"""

import os
import sys
from main import app
from database import db
import models
from datetime import datetime, timedelta

def add_more_sample_data():
    """Thêm ít nhất 5 bản ghi cho mỗi bảng"""
    
    with app.app_context():
        try:
            print("🚀 Bắt đầu thêm dữ liệu mẫu...")
            
            # 1. Thêm Department (5 bộ phận mới)
            print("\n📁 Thêm bộ phận...")
            new_departments = [
                models.Department(code="SX-C", name="Xưởng Sản Xuất C", description="Phân xưởng sản xuất linh kiện"),
                models.Department(code="SX-D", name="Xưởng Sản Xuất D", description="Phân xưởng lắp ráp"),
                models.Department(code="QC", name="Phòng Kiểm Soát Chất Lượng", description="Phòng QC/QA"),
                models.Department(code="KHO", name="Phòng Kho", description="Quản lý kho nguyên liệu và thành phẩm"),
                models.Department(code="HC", name="Phòng Hành Chính", description="Phòng hành chính nhân sự"),
            ]
            
            for dept in new_departments:
                existing = models.Department.query.filter_by(code=dept.code).first()
                if not existing:
                    db.session.add(dept)
            
            db.session.commit()
            print(f"  ✓ Đã thêm bộ phận, tổng: {models.Department.query.count()}")
            
            # 2. Thêm User (5 user mới)
            print("\n👥 Thêm người dùng...")
            dept_sx_c = models.Department.query.filter_by(code="SX-C").first()
            dept_qc = models.Department.query.filter_by(code="QC").first()
            dept_kho = models.Department.query.filter_by(code="KHO").first()
            dept_hc = models.Department.query.filter_by(code="HC").first()
            
            new_users = [
                ("user_sx_c", "Nguyễn Văn C", dept_sx_c.id if dept_sx_c else None),
                ("user_qc", "Trần Thị D", dept_qc.id if dept_qc else None),
                ("user_kho", "Lê Văn E", dept_kho.id if dept_kho else None),
                ("user_hc", "Phạm Thị F", dept_hc.id if dept_hc else None),
                ("user_kt2", "Hoàng Văn G", models.Department.query.filter_by(code="KT").first().id if models.Department.query.filter_by(code="KT").first() else None),
            ]
            
            for username, full_name, dept_id in new_users:
                existing = models.User.query.filter_by(username=username).first()
                if not existing:
                    user = models.User(username=username, full_name=full_name, role="user", department_id=dept_id)
                    user.set_password("123456")
                    db.session.add(user)
            
            db.session.commit()
            print(f"  ✓ Đã thêm người dùng, tổng: {models.User.query.count()}")
            
            # 3. Thêm MachineType (5 loại máy mới)
            print("\n🏭 Thêm loại máy...")
            new_machine_types = [
                models.MachineType(
                    code="LATHE",
                    name="Máy tiện",
                    description="Máy tiện cơ khí",
                    maintenance_cycle="Hàng tuần",
                    general_content="Kiểm tra động cơ và hệ thống truyền động",
                    department_id=dept_sx_c.id if dept_sx_c else None
                ),
                models.MachineType(
                    code="DRILL",
                    name="Máy khoan",
                    description="Máy khoan cột",
                    maintenance_cycle="Hàng tuần",
                    general_content="Kiểm tra mũi khoan và hệ thống kẹp",
                    department_id=dept_sx_c.id if dept_sx_c else None
                ),
                models.MachineType(
                    code="GRIND",
                    name="Máy mài",
                    description="Máy mài phẳng",
                    maintenance_cycle="Hàng tháng",
                    general_content="Kiểm tra đá mài và hệ thống làm mát",
                    department_id=dept_qc.id if dept_qc else None
                ),
                models.MachineType(
                    code="ROBOT",
                    name="Robot công nghiệp",
                    description="Robot lắp ráp tự động",
                    maintenance_cycle="Hàng quý",
                    general_content="Kiểm tra hệ thống điều khiển và cánh tay robot",
                    department_id=dept_sx_c.id if dept_sx_c else None
                ),
                models.MachineType(
                    code="CONV",
                    name="Băng chuyền",
                    description="Hệ thống băng chuyền tự động",
                    maintenance_cycle="Hàng tuần",
                    general_content="Kiểm tra motor và băng tải",
                    department_id=dept_kho.id if dept_kho else None
                ),
            ]
            
            for mt in new_machine_types:
                existing = models.MachineType.query.filter_by(code=mt.code).first()
                if not existing:
                    db.session.add(mt)
            
            db.session.commit()
            print(f"  ✓ Đã thêm loại máy, tổng: {models.MachineType.query.count()}")
            
            # 4. Thêm Equipment (10 thiết bị mới)
            print("\n⚙️ Thêm thiết bị...")
            lathe_type = models.MachineType.query.filter_by(code="LATHE").first()
            drill_type = models.MachineType.query.filter_by(code="DRILL").first()
            grind_type = models.MachineType.query.filter_by(code="GRIND").first()
            robot_type = models.MachineType.query.filter_by(code="ROBOT").first()
            conv_type = models.MachineType.query.filter_by(code="CONV").first()
            
            new_equipment = [
                ("LATHE-001", "Máy tiện CNC Takisawa", lathe_type.id if lathe_type else None, dept_sx_c.id if dept_sx_c else None),
                ("LATHE-002", "Máy tiện vạn năng Johnford", lathe_type.id if lathe_type else None, dept_sx_c.id if dept_sx_c else None),
                ("DRILL-001", "Máy khoan cột 40mm", drill_type.id if drill_type else None, dept_sx_c.id if dept_sx_c else None),
                ("DRILL-002", "Máy khoan radial Z3050", drill_type.id if drill_type else None, dept_sx_c.id if dept_sx_c else None),
                ("GRIND-001", "Máy mài phẳng 400x800", grind_type.id if grind_type else None, dept_qc.id if dept_qc else None),
                ("GRIND-002", "Máy mài tròn ngoài", grind_type.id if grind_type else None, dept_qc.id if dept_qc else None),
                ("ROBOT-001", "Robot ABB IRB 6700", robot_type.id if robot_type else None, dept_sx_c.id if dept_sx_c else None),
                ("ROBOT-002", "Robot FANUC M-20iA", robot_type.id if robot_type else None, dept_sx_c.id if dept_sx_c else None),
                ("CONV-001", "Băng chuyền 10m", conv_type.id if conv_type else None, dept_kho.id if dept_kho else None),
                ("CONV-002", "Băng chuyền 20m", conv_type.id if conv_type else None, dept_kho.id if dept_kho else None),
            ]
            
            for code, name, machine_type_id, dept_id in new_equipment:
                existing = models.Equipment.query.filter_by(code=code).first()
                if not existing:
                    equipment = models.Equipment(
                        code=code,
                        name=name,
                        machine_type_id=machine_type_id,
                        department_id=dept_id,
                        maintenance_cycle="Hàng tuần" if machine_type_id else None
                    )
                    db.session.add(equipment)
            
            db.session.commit()
            print(f"  ✓ Đã thêm thiết bị, tổng: {models.Equipment.query.count()}")
            
            # 5. Thêm InspectionCriteria (10 hạng mục mới)
            print("\n📋 Thêm hạng mục kiểm tra...")
            
            # Global criteria
            global_criteria = [
                models.InspectionCriteria(
                    name="Kiểm tra vệ sinh máy móc",
                    evaluation_standard="Máy sạch sẽ, không bụi bẩn, dầu mỡ",
                    evaluation_method="Quan sát trực tiếp",
                    is_global=True,
                    order=5
                ),
                models.InspectionCriteria(
                    name="Kiểm tra nút khẩn cấp",
                    evaluation_standard="Nút khẩn cấp hoạt động tốt, dễ tiếp cận",
                    evaluation_method="Test thử nút khẩn cấp",
                    is_global=True,
                    order=6
                ),
            ]
            
            for criteria in global_criteria:
                existing = models.InspectionCriteria.query.filter_by(name=criteria.name).first()
                if not existing:
                    db.session.add(criteria)
            
            # Specific criteria cho từng loại máy
            specific_criteria = [
                # Lathe criteria
                (lathe_type, "Kiểm tra mâm cặp", "Mâm cặp kẹp chặt, không rơ", "Kiểm tra độ kẹp chặt", 40),
                (lathe_type, "Kiểm tra bàn trượt", "Bàn trượt êm, không kẹt", "Vận hành thử", 41),
                # Drill criteria
                (drill_type, "Kiểm tra mũi khoan", "Mũi khoan sắc, không mòn", "Quan sát trực tiếp", 50),
                (drill_type, "Kiểm tra bàn máy", "Bàn máy phẳng, không cong vênh", "Kiểm tra bằng thước", 51),
                # Grind criteria
                (grind_type, "Kiểm tra đá mài", "Đá mài còn đủ, không vỡ", "Quan sát", 60),
                (grind_type, "Kiểm tra dung dịch làm mát", "Dung dịch sạch, đủ mức", "Kiểm tra mực", 61),
                # Robot criteria
                (robot_type, "Kiểm tra cánh tay robot", "Di chuyển chính xác, không rung", "Chạy chương trình test", 70),
                (robot_type, "Kiểm tra hệ thống cảm biến", "Cảm biến hoạt động tốt", "Test từng cảm biến", 71),
            ]
            
            for machine_type, name, standard, method, order in specific_criteria:
                if machine_type:
                    existing = models.InspectionCriteria.query.filter_by(name=name).first()
                    if not existing:
                        criteria = models.InspectionCriteria(
                            name=name,
                            evaluation_standard=standard,
                            evaluation_method=method,
                            is_global=False,
                            order=order
                        )
                        criteria.machine_types.append(machine_type)
                        db.session.add(criteria)
            
            db.session.commit()
            print(f"  ✓ Đã thêm hạng mục kiểm tra, tổng: {models.InspectionCriteria.query.count()}")
            
            # 6. Thêm ExternalEquipment (10 bản ghi mới)
            print("\n📦 Thêm thiết bị external...")
            external_equipment_data = [
                ("EXT-031", "Máy phay CNC 5 trục"),
                ("EXT-032", "Máy cắt Laser Fiber"),
                ("EXT-033", "Máy uốn ống NC"),
                ("EXT-034", "Máy ép kim loại 200T"),
                ("EXT-035", "Máy hàn TIG tự động"),
                ("EXT-036", "Máy sơn tĩnh điện"),
                ("EXT-037", "Máy đo 3D CMM"),
                ("EXT-038", "Máy thử độ cứng"),
                ("EXT-039", "Máy nén khí 10HP"),
                ("EXT-040", "Máy sấy công nghiệp"),
            ]
            
            for code, name in external_equipment_data:
                existing = models.ExternalEquipment.query.filter_by(code=code).first()
                if not existing:
                    ext_eq = models.ExternalEquipment(code=code, name=name)
                    db.session.add(ext_eq)
            
            db.session.commit()
            print(f"  ✓ Đã thêm thiết bị external, tổng: {models.ExternalEquipment.query.count()}")
            
            # 7. Thêm InspectionRecord (5 bản ghi kiểm tra mẫu)
            print("\n🔍 Thêm bản ghi kiểm tra...")
            cnc_001 = models.Equipment.query.filter_by(code="CNC-001").first()
            lathe_001 = models.Equipment.query.filter_by(code="LATHE-001").first()
            drill_001 = models.Equipment.query.filter_by(code="DRILL-001").first()
            
            if cnc_001:
                for i in range(3):
                    record = models.InspectionRecord(
                        equipment_id=cnc_001.id,
                        inspection_date=datetime.now() - timedelta(days=i*7),
                        inspector_name=f"Nguyễn Văn {chr(65+i)}",
                        notes=f"Kiểm tra định kỳ lần {i+1}"
                    )
                    db.session.add(record)
            
            if lathe_001:
                record = models.InspectionRecord(
                    equipment_id=lathe_001.id,
                    inspection_date=datetime.now() - timedelta(days=3),
                    inspector_name="Trần Văn B",
                    notes="Kiểm tra sau sửa chữa"
                )
                db.session.add(record)
            
            if drill_001:
                record = models.InspectionRecord(
                    equipment_id=drill_001.id,
                    inspection_date=datetime.now() - timedelta(days=1),
                    inspector_name="Lê Thị C",
                    notes="Kiểm tra định kỳ"
                )
                db.session.add(record)
            
            db.session.commit()
            print(f"  ✓ Đã thêm bản ghi kiểm tra, tổng: {models.InspectionRecord.query.count()}")
            
            # 8. Thêm InspectionResult (5 kết quả mẫu)
            print("\n✅ Thêm kết quả kiểm tra...")
            latest_records = models.InspectionRecord.query.order_by(models.InspectionRecord.id.desc()).limit(3).all()
            global_criteria_list = models.InspectionCriteria.query.filter_by(is_global=True).limit(3).all()
            
            for record in latest_records:
                for criteria in global_criteria_list[:2]:  # Chỉ thêm 2 criteria cho mỗi record
                    result = models.InspectionResult(
                        record_id=record.id,
                        criteria_id=criteria.id,
                        equipment_code=record.equipment.code,
                        actual_issue="Không có vấn đề",
                        evaluation_before=True,
                        evaluation_after=True
                    )
                    db.session.add(result)
            
            db.session.commit()
            print(f"  ✓ Đã thêm kết quả kiểm tra, tổng: {models.InspectionResult.query.count()}")
            
            print("\n✅ Hoàn thành thêm dữ liệu!")
            print("\n📊 Tổng kết:")
            print(f"  - Bộ phận: {models.Department.query.count()}")
            print(f"  - Người dùng: {models.User.query.count()}")
            print(f"  - Loại máy: {models.MachineType.query.count()}")
            print(f"  - Thiết bị: {models.Equipment.query.count()}")
            print(f"  - Thiết bị External: {models.ExternalEquipment.query.count()}")
            print(f"  - Hạng mục kiểm tra: {models.InspectionCriteria.query.count()}")
            print(f"  - Bản ghi kiểm tra: {models.InspectionRecord.query.count()}")
            print(f"  - Kết quả kiểm tra: {models.InspectionResult.query.count()}")
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Lỗi: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

if __name__ == "__main__":
    add_more_sample_data()
    print("🎉 Hoàn tất!")
