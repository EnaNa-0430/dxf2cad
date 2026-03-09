import cadquery as cq

# Create the base plate from the polyline
base_plate = (
    cq.Workplane("XY")
    .polyline([(50, 0), (0, 0), (0, 50), (50, 50)])
    .close()  # Close the polyline to form a square
    .extrude(10)  # Extrude to create the 3D solid
)

# Subtract the circular hole from the top face
base_plate = (
    base_plate
    .faces(">Z")  # Select the top face
    .workplane()  # Create a workplane on the selected face
    .moveTo(25, 10)  # Move to the circle center location
    .circle(3)  # Create a circle with radius 3mm
    .cutThruAll()  # Cut the hole completely through
)

result = base_plate