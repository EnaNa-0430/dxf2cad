import ezdxf

def create_complex_dxf(filename):
    doc = ezdxf.new()
    msp = doc.modelspace()
    
    # 1. Main Body (Rectangle 60x40)
    # Bottom-left at (0,0)
    msp.add_lwpolyline([(0, 0), (60, 0), (60, 40), (0, 40), (0, 0)])
    
    # 2. Pin Array (2 rows x 4 cols of circles)
    # Pins are radius 2, spaced 10 units apart
    # Starting at (10, 10)
    start_x, start_y = 10, 10
    spacing_x, spacing_y = 10, 15
    radius = 2.0
    
    for row in range(2):
        for col in range(4):
            cx = start_x + col * spacing_x
            cy = start_y + row * spacing_y
            msp.add_circle((cx, cy), radius)
            
    # 3. Heat Sink Fins (Parallel lines on top)
    # Attached to top edge (y=40)
    # Fins are 5 units high, spaced 5 units apart
    fin_height = 10
    num_fins = 8
    fin_spacing = 60 / num_fins # 7.5
    
    for i in range(num_fins + 1):
        x = i * fin_spacing
        if x > 60: break
        # Vertical fin lines
        msp.add_line((x, 40), (x, 40 + fin_height))
        
    # Top line connecting fins (optional, but let's keep it simple as just fins sticking out)
    # Or maybe a zig-zag? Let's do simple parallel lines for now to test "Parallel Lines" detection.
    
    doc.saveas(filename)
    print(f"Created {filename}")

if __name__ == "__main__":
    create_complex_dxf("data/complex_sample.dxf")
