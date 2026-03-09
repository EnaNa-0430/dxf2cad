import ezdxf
from ezdxf.addons.drawing import RenderContext, Frontend
from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
import matplotlib.pyplot as plt

def dxf_to_png(dxf_path, img_path):
    # 1. 加载文件
    doc = ezdxf.readfile(dxf_path)
    msp = doc.modelspace()

    # 2. 创建渲染上下文
    fig = plt.figure(figsize=(10, 10))
    ax = fig.add_axes([0, 0, 1, 1])
    ctx = RenderContext(doc)
    out = MatplotlibBackend(ax)
    
    # 3. 运行渲染器
    Frontend(ctx, out).draw_layout(msp, finalize=True)

    # 4. 保存图片
    fig.savefig(img_path, dpi=300)
    plt.close(fig)
    print(f"原始 DXF 已导出至: {img_path}")

# 使用示例
# dxf_to_png("complex_sample.dxf", "original_dxf_view.png")

dxf_to_png("standard_part.dxf", "original_dxf_view.png")