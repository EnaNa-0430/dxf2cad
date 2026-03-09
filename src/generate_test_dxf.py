import ezdxf

def create_test_dxf(filename):
    doc = ezdxf.new()
    msp = doc.modelspace()
    
    # Draw a rectangle (100x50)
    msp.add_line((0, 0), (100, 0))
    msp.add_line((100, 0), (100, 50))
    msp.add_line((100, 50), (0, 50))
    msp.add_line((0, 50), (0, 0))
    
    # Draw a circle in the center (radius 10)
    msp.add_circle((50, 25), 10)
    
    doc.saveas(filename)
    print(f"Created {filename}")

if __name__ == "__main__":
    create_test_dxf("data/sample.dxf")
