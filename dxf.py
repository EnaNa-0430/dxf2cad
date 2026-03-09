import ezdxf
import os

def create_test_dxf(filename, entities_func):
    if not os.path.exists("data"): os.makedirs("data")
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()
    entities_func(msp)
    path = os.path.join("data", filename)
    doc.saveas(path)
    print(f"已生成测试文件: {path}")

# 场景 A: 基础散热板 (验证 HeatSink 和 PinArray)
def build_complex_sample(msp):
    # 底座 (60x40 矩形)
    msp.add_line((0, 0), (60, 0)); msp.add_line((60, 0), (60, 40))
    msp.add_line((60, 40), (0, 40)); msp.add_line((0, 40), (0, 0))
    # PinArray (3x4 网格, 半径 2)
    for r in range(3):
        for c in range(4):
            msp.add_circle(center=(10 + c*10, 10 + r*8), radius=2)
    # HeatSink (6 片鳍片, 位于 y=40 边缘)
    for i in range(6):
        msp.add_line((5 + i*10, 40), (5 + i*10, 55))

# 场景 B: 密集引脚外壳 (验证大规模 PinArray 识别)
def build_dense_pins(msp):
    msp.add_line((0, 0), (100, 0)); msp.add_line((100, 0), (100, 100))
    msp.add_line((100, 100), (0, 100)); msp.add_line((0, 100), (0, 0))
    for r in range(10):
        for c in range(10):
            msp.add_circle(center=(5 + c*10, 5 + r*10), radius=1)

# 场景 C: 多义性边缘测试 (测试精度 1e-4 的容错性)
def build_edge_case(msp):
    # 故意制造微小的坐标偏差
    msp.add_line((0, 0), (50.00001, 0))
    msp.add_line((50, 0), (50, 50))
    msp.add_circle(center=(25, 25), radius=5)

if __name__ == "__main__":
    create_test_dxf("complex_sample.dxf", build_complex_sample)
    create_test_dxf("dense_pins.dxf", build_dense_pins)
    create_test_dxf("edge_case.dxf", build_edge_case)