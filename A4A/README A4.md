# A4: Accessibility tool

**Group number:** 3  
**Focus area:** Architecture  
**BIM use:** Code Validation

For A4 we have chosen to develop an independent tool based on our use case from A2.

## About the tool

### Problem / Claim

We want to investigate whether a building is accessible to users with physical disabilities. In particular, we want to check whether wheelchair users can move between floors, pass through doors and use the bathroom facilities. By doing some of these checks directly in the IFC model, we hope to make it easier for the architect to find accessibility problems during the design phase.

### Where we found the problem

In [A2](../A2/README.md) we chose to review the report for Building #2601. We wanted to see whether the building would also be well-functioning for users with reduced mobility. We have made the tool so that it can be used on other IFC models as well.

### Description of the tool

Our tool uses IfcOpenShell to extract information from the IFC model. We have divided the analysis into three parts.

#### 1. Doors

The tool finds all elements classified as `IfcDoor` and checks whether their width is at least 0.77 m. This is the minimum free passage width given for relevant doors in BR18 §52 and §56. If a door is narrower than this, the tool adds its name, width, floor and GlobalId to the report so that the architect can locate it in the model. If the actual free passage width is not given, the overall width of the door is used for an initial check.

#### 2. Stairs, elevators and ramps

When the tool finds stairs, it looks for elevators and ramps on the same floor. It checks both the floor an element belongs to and any other floors it is connected to through IFC references.

If a ramp is found, the tool checks the following requirements from BR18 §56:

- The slope should not exceed 1:20 (5%).
- The clear width should be at least 1.30 m.

If both requirements are met, the ramp is considered a possible alternative to the stairs. We still need to check whether the elevator or ramp actually connects the floors in question. The remaining ramp requirements and whether an elevator is required under BR18 §244 also need to be checked separately.

#### 3. Bathrooms

The tool finds bathroom spaces and checks whether an accessible bathroom can be identified on the same floor. This is based on BR18 §214, which concerns publicly accessible bathrooms.

Not all models have rooms named as bathrooms. To account for this, we have also made the tool look for toilet fixtures and the spaces they belong to. If the toilets are only connected to a floor and not to a room, the tool can still tell us which floors have toilets, but it cannot check whether the bathrooms are accessible.

#### Results

When the tool has run all three checks, it prints a report in the terminal and saves it as `accessibility_report.txt`. The report shows which elements need to be looked at and where information is missing from the model. The architect can then use the results to decide what changes need to be made.

The tool only checks parts of BR18 and does not make any changes to the IFC model.

### Instructions to run the tool

1. Make sure Python is installed on your computer.
2. Open the A4 folder in VS Code.
3. Open the terminal and install IfcOpenShell by typing:

   `python -m pip install ifcopenshell`

4. Open `main.py` and change the file path at the beginning of the script to where you have saved your IFC model. For example:

   ```python
   model_path = Path(r"C:\Models\B308X.ifc")
   ```

5. Run the script using the Run button in VS Code or by typing `python main.py` in the terminal.
6. Read the results in the terminal or open `accessibility_report.txt`. The location of the report is given at the end of the analysis.

Keep the IFC model on your own computer and do not upload it to GitHub.

## Advanced Building Design

### What stage would the tool be useful in?

We believe the tool would be most useful in Stage B (Optioneering), seeing as the layout of the building is still being developed. If accessibility problems are found at this stage, the architect can make changes to the design before the other disciplines get too far into their work.

The tool could also be used in Stage A to look at the existing building and again in Stages C and D to see if any changes made later in the project have affected accessibility.

### Which subjects might use the tool?

The tool would mainly be used within Architecture, as it looks at doors, bathrooms and access between floors. It could also be useful for Project Management, Build and Indoor & Energy / MEP, since changes to the layout, such as moving a bathroom or adding an elevator, can affect the work of these departments as well.

### What information is required in the model for the tool to work?

While developing the tool, we have tried to account for the fact that the information we are looking for might not always be given in the model. We have therefore included a few different ways of finding and checking the elements.

| What we are checking | What we would like to find in the model | What we look for if this is not given |
| --- | --- | --- |
| Doors (`IfcDoor`) | The actual free passage width of the door (`ClearPassageWidth`). | The overall width of the door (`OverallWidth`). |
| Floor location (`IfcBuildingStorey`) | Information on which floor each element belongs to. | For rooms, we also look at which floor the space is part of in the IFC hierarchy. If no floor can be found, the location is shown as unknown. |
| Stairs (`IfcStair`) | Information on the floors the stairs are associated with. | If no additional floors are referenced, we use the floor the stair belongs to. |
| Elevators (`IfcTransportElement`) | An element classified as `ELEVATOR` and information on its floors. | If the type does not identify the element, we look for words such as 'elevator' or 'lift' in its information. If no elevator is found on the floor, we look for a ramp. |
| Ramps (`IfcRamp`) | Ramps with individual flights (`IfcRampFlight`) and floor information. | We also look for ramp flights that are modelled separately. |
| Ramp dimensions | The slope and clear width (`Slope` and `ClearWidth` in `Pset_RampFlightCommon`). | If either measurement is missing, we cannot check both requirements. We still report a measurement that does not meet its requirement. |
| Bathrooms (`IfcSpace`) | Rooms identified as bathrooms or rooms with toilets connected to them. | We look for names or descriptions containing words such as 'WC', 'toilet' or 'bathroom'. |
| Toilets (`IfcFlowTerminal`) | Toilets classified as `TOILETPAN` and connected to a room. | We look for elements with 'toilet' in their information. If the toilet is not connected to a room, we try to find its floor. |
| Accessible bathrooms | Information on whether the room is accessible (`HandicapAccessible` in `Pset_SpaceCommon`). | If this property is not given, we look for words such as 'accessible', 'wheelchair' or 'handicap' in the room information. |
| Units | Length and angle units for the measurements. | If a property has no unit of its own, we use the corresponding project unit. |

An example of why this is useful is the bathroom check. Even if a room has not been named as a bathroom, we can identify it if a toilet is connected to it. If the model only has floor spaces and no individual rooms, we can still find out which floors have toilets, but we cannot determine whether the bathrooms are accessible.

The same goes for the door width. We can still check the overall width if the free passage width is not given, but we cannot be sure that the actual opening a wheelchair user can pass through is as wide. A bathroom named 'Accessible WC' also does not necessarily meet all the requirements in BR18. We therefore make it clear in the report when more information or a further check is needed.

## IDS

We have developed an [IDS](accessibility.ids) to check whether the model contains the information we would like to have available when running our tool. This includes information about door widths, floor locations, ramp dimensions and the classification of bathrooms. 

If some of this information is missing, the tool can in certain cases look for alternative information and still carry out parts of the analysis. The IDS therefore helps identify what information could be added to the model to make the results more reliable. 

The IDS has been developed based on the [buildingSMART IDS documentation](https://github.com/buildingSMART/IDS/tree/development)


## Software license

As described in A2, we have chosen the GPL-3.0 license.
