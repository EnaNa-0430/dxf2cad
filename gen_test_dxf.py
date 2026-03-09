import ezdxf

def create_standard_case(filename):
    """创建一个包含已定义元素（Line, Circle, Arc, LWPolyline）的标准测试件"""
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()

    # 1. 已定义元素：LWPOLYLINE (底座外轮廓)
    # 注意：参数名应为 close=True
    msp.add_lwpolyline([(0, 0), (100, 0), (100, 100), (0, 100)], close=True)

    # 2. 已定义元素：CIRCLE (用于测试 PinArray 识别)
    # 半径 2.0，2x2 阵列
    for r in range(2):
        for c in range(2):
            msp.add_circle((20 + c*10, 20 + r*10), radius=2.0)

    # 3. 已定义元素：LINE (用于测试 HeatSink 识别)
    # 三条垂直线
    for i in range(3):
        x = 60 + i*5
        msp.add_line((x, 60), (x, 90))

    # 4. 已定义元素：ARC
    msp.add_arc(center=(80, 20), radius=5, start_angle=0, end_angle=180)

    doc.saveas(filename)
    print(f"成功生成标准件: {filename}")

def create_mixed_case(filename):
    """创建一个包含未定义元素（Text, Ellipse, Spline）的文件"""
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()

    # 已定义：简单的矩形轮廓
    msp.add_lwpolyline([(0, 0), (50, 0), (50, 50), (0, 50)], close=True)

    # --- 以下为未定义元素，你的 Drawing2CAD 脚本应当忽略它们而不报错 ---
    
    # 未定义：TEXT
    msp.add_text("IGNORE ME").set_placement((5, 40))

    # 未定义：ELLIPSE (椭圆)
    msp.add_ellipse(center=(25, 25), major_axis=(10, 0), ratio=0.5)

    # 未定义：SPLINE (样条曲线)
    msp.add_spline(fit_points=[(10, 10), (20, 30), (40, 10)])

    # 已定义：一个普通的圆孔
    msp.add_circle((25, 10), radius=3)

    doc.saveas(filename)
    print(f"成功生成混合件: {filename}")

if __name__ == "__main__":
    create_standard_case("standard_part.dxf")
    create_mixed_case("mixed_part.dxf")