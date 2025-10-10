# Draw.io to D3DAG Converter

A Python tool that converts Draw.io XML files into interactive D3DAG visualizations, extracting parent-child relationships, labels, links, and custom variables.

## Features

- **XML Parsing**: Extracts nodes and relationships from Draw.io XML files
- **Data Cleaning**: Removes unnecessary metadata (mxGeometry, styles, XML headers)
- **Relationship Mapping**: Identifies parent-child relationships between nodes
- **Custom Variables**: Extracts custom attributes from UserObject and Object elements
- **Interactive Visualization**: Creates HTML files with D3DAG force-directed graphs
- **Multiple Formats**: Outputs both JSON data and HTML visualizations

## Files

- `main.py` - Interactive script for selecting and converting XML files
- `drawio_to_d3dag.py` - Core conversion library with XML parser and D3DAG generator
- `requirements.txt` - Dependencies (uses only Python standard library)

## Usage

### Interactive Mode
```bash
python main.py
```
This will:
1. List all XML files in the current directory
2. Let you select which file to convert
3. Generate JSON data and HTML visualization
4. Optionally open the visualization in your browser

### Command Line Mode
```bash
python drawio_to_d3dag.py <xml_file>
```
Example:
```bash
python drawio_to_d3dag.py JobFinder.drawio.xml
```

## Output Files

For each XML file, the converter generates:
- `*_d3dag.json` - Structured data with nodes and relationships
- `*_d3dag.html` - Interactive D3DAG visualization

## Data Structure

The JSON output contains:
```json
{
  "diagram_name": "Diagram Name",
  "nodes": [
    {
      "id": "node_id",
      "label": "Node Label",
      "custom_vars": {
        "link": "https://example.com",
        "pvar": "custom_value"
      },
      "type": "vertex|user_object|object"
    }
  ],
  "edges": [
    {
      "source": "source_node_id",
      "target": "target_node_id",
      "custom_vars": {}
    }
  ],
  "metadata": {
    "total_nodes": 5,
    "total_edges": 4,
    "source_file": "example.xml"
  }
}
```

## Supported Elements

- **mxCell vertices**: Standard nodes with labels and custom attributes
- **mxCell edges**: Relationships between nodes (source → target)
- **UserObject**: Custom objects with labels and links
- **Object**: Custom objects with labels and variables

## Visualization Features

- **Force-directed layout**: Nodes automatically position themselves
- **Interactive dragging**: Click and drag nodes to reposition
- **Hover tooltips**: Show detailed information about nodes
- **Responsive design**: Works on different screen sizes
- **Custom variables display**: Shows all extracted custom attributes

## Example

Converting `Testio.drawio.xml`:
```
Processing: Testio.drawio.xml

Diagram: Strona-1
Source: Testio.drawio.xml
Nodes: 2
Edges: 1

Nodes:
  - nwclelm2Sic2qAmiSeI--1: DNode
  - nwclelm2Sic2qAmiSeI--2: KNode

Relationships:
  - KNode -> DNode

[OK] D3DAG data saved to: Testio.drawio_d3dag.json
[OK] D3DAG visualization saved to: Testio.drawio_d3dag.html
```

## Requirements

- Python 3.6+
- No external dependencies (uses only standard library)

## Browser Compatibility

The generated HTML visualizations work with modern browsers that support:
- SVG
- D3.js v7
- ES6 JavaScript features
