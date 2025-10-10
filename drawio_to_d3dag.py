#!/usr/bin/env python3
"""
Draw.io XML to D3DAG Converter

This script parses Draw.io XML files and converts them to D3DAG visualizations.
It extracts parent-child relationships, labels, links, and custom variables.
"""

import xml.etree.ElementTree as ET
import json
import sys
import os
from typing import Dict, List, Any, Optional
import re


class DrawioToD3DAGConverter:
    def __init__(self, xml_file_path: str):
        self.xml_file_path = xml_file_path
        self.nodes = {}
        self.edges = []
        self.diagram_name = ""
        self.global_arrows_enabled = False
        self.edge_labels = {}  # Store edge labels by parent edge ID
        
    def clean_html_content(self, content: str) -> str:
        """Clean HTML entities and tags from content"""
        if not content:
            return ""
        
        # Decode HTML entities
        content = content.replace("&amp;", "&")
        content = content.replace("&lt;", "<")
        content = content.replace("&gt;", ">")
        content = content.replace("&quot;", '"')
        
        # Remove HTML tags
        content = re.sub(r'<[^>]+>', '', content)
        
        # Clean up whitespace
        content = content.strip()
        
        return content
    
    def extract_custom_variables(self, element: ET.Element) -> Dict[str, Any]:
        """Extract custom variables from element attributes"""
        custom_vars = {}
        
        # Check all attributes for custom variables (excluding standard ones)
        standard_attrs = {'id', 'style', 'vertex', 'parent', 'source', 'target', 'edge'}
        
        for attr_name, attr_value in element.attrib.items():
            if attr_name not in standard_attrs:
                custom_vars[attr_name] = attr_value
        
        return custom_vars
    
    def _detect_global_arrow_setting(self, root: ET.Element):
        """Detect if arrows are enabled globally in the diagram"""
        mxGraphModel = root.find('.//mxGraphModel')
        if mxGraphModel is not None:
            arrows_setting = mxGraphModel.get('arrows', '0')
            self.global_arrows_enabled = (arrows_setting == '1')
            print(f"Global arrows setting: {'enabled' if self.global_arrows_enabled else 'disabled'}")
    
    def parse_xml(self) -> Dict[str, Any]:
        """Parse the Draw.io XML file and extract nodes and relationships"""
        try:
            tree = ET.parse(self.xml_file_path)
            root = tree.getroot()
            
            # Extract diagram name
            diagram = root.find('.//diagram')
            if diagram is not None:
                self.diagram_name = diagram.get('name', 'Unknown Diagram')
            
            # Detect global arrow setting
            self._detect_global_arrow_setting(root)
            
            # Find all mxCell elements
            mx_cells = root.findall('.//mxCell')
            
            # First pass: Extract edge labels
            for cell in mx_cells:
                style = cell.get('style', '')
                if 'edgeLabel' in style:
                    parent_id = cell.get('parent')
                    label_text = cell.get('value', '')
                    if parent_id and label_text:
                        self.edge_labels[parent_id] = self.clean_html_content(label_text)
                        print(f"Found edge label for {parent_id}: {label_text}")
            
            # Second pass: Process nodes and edges
            for cell in mx_cells:
                cell_id = cell.get('id')
                if not cell_id:
                    continue
                
                # Skip root cells
                if cell_id in ['0', '1']:
                    continue
                
                # Skip edge labels (already processed)
                style = cell.get('style', '')
                if 'edgeLabel' in style:
                    continue
                
                # Check if it's a vertex (node)
                if cell.get('vertex') == '1':
                    self._process_vertex(cell)
                
                # Check if it's an edge (relationship)
                elif cell.get('edge') == '1':
                    self._process_edge(cell)
            
            # Process UserObject and Object elements
            self._process_custom_objects(root)
            
            return self._build_d3dag_data()
            
        except ET.ParseError as e:
            print(f"Error parsing XML file: {e}")
            return {}
        except Exception as e:
            print(f"Error processing file: {e}")
            return {}
    
    def _process_vertex(self, cell: ET.Element):
        """Process a vertex (node) element"""
        cell_id = cell.get('id')
        value = cell.get('value', '')
        
        # Clean the label
        label = self.clean_html_content(value)
        
        # Extract custom variables
        custom_vars = self.extract_custom_variables(cell)
        
        self.nodes[cell_id] = {
            'id': cell_id,
            'label': label,
            'custom_vars': custom_vars,
            'type': 'vertex'
        }
    
    def _process_edge(self, cell: ET.Element):
        """Process an edge (relationship) element"""
        source_id = cell.get('source')
        target_id = cell.get('target')
        
        if source_id and target_id:
            # Extract custom variables from edge
            custom_vars = self.extract_custom_variables(cell)
            
            # Extract arrow information from style attribute
            style = cell.get('style', '')
            arrow_info = self._extract_arrow_info(style)
            
            # Apply implicit arrow logic based on global setting
            if self.global_arrows_enabled:
                if not arrow_info:
                    # No explicit arrows found, apply default arrows (endArrow by default)
                    arrow_info = {
                        'endArrow': 'classic',
                        'endFill': '1'
                    }
                    print(f"Applied default arrows to edge {source_id} -> {target_id}")
                else:
                    print(f"Using explicit arrows for edge {source_id} -> {target_id}: {arrow_info}")
            elif arrow_info:
                print(f"Global arrows disabled, using explicit arrows for edge {source_id} -> {target_id}: {arrow_info}")
            
            # Handle bidirectional arrows
            has_start_arrow = arrow_info and 'startArrow' in arrow_info and arrow_info['startArrow'] != 'none'
            has_end_arrow = arrow_info and 'endArrow' in arrow_info and arrow_info['endArrow'] != 'none'
            
            # Determine if we need to create forward and/or reverse edges
            create_forward_edge = True
            create_reverse_edge = False
            
            # Build forward edge arrow info
            forward_arrow_info = {}
            if has_end_arrow:
                forward_arrow_info = {k: v for k, v in arrow_info.items() if k.startswith('end')}
            elif has_start_arrow and not has_end_arrow:
                # When only startArrow exists, the forward edge also gets an arrow (bidirectional)
                forward_arrow_info = {
                    'endArrow': arrow_info['startArrow'],
                    'endFill': arrow_info.get('startFill', '1')
                }
            
            # Build reverse edge arrow info if startArrow exists
            reverse_arrow_info = {}
            if has_start_arrow:
                create_reverse_edge = True
                reverse_arrow_info = {
                    'endArrow': arrow_info['startArrow'],
                    'endFill': arrow_info.get('startFill', '1')
                }
            
            # Get edge label if exists
            edge_label = self.edge_labels.get(cell.get('id'), '')
            
            # Create forward edge
            if create_forward_edge:
                forward_custom_vars = custom_vars.copy()
                if forward_arrow_info:
                    forward_custom_vars.update(forward_arrow_info)
                
                edge_data = {
                    'source': source_id,
                    'target': target_id,
                    'custom_vars': forward_custom_vars
                }
                
                # Add label if present
                if edge_label:
                    edge_data['label'] = edge_label
                
                self.edges.append(edge_data)
                arrow_type = "WITH arrow" if forward_arrow_info else "no arrow"
                label_info = f" (label: {edge_label})" if edge_label else ""
                print(f"Created forward edge {arrow_type}: {source_id} -> {target_id}{label_info}")
            
            # Create reverse edge if needed (for bidirectional connections)
            if create_reverse_edge:
                reverse_custom_vars = custom_vars.copy()
                if reverse_arrow_info:
                    reverse_custom_vars.update(reverse_arrow_info)
                
                reverse_edge_data = {
                    'source': target_id,  # Reversed!
                    'target': source_id,  # Reversed!
                    'custom_vars': reverse_custom_vars
                }
                
                # Add same label to reverse edge
                if edge_label:
                    reverse_edge_data['label'] = edge_label
                
                self.edges.append(reverse_edge_data)
                label_info = f" (label: {edge_label})" if edge_label else ""
                print(f"Created reverse edge WITH arrow (bidirectional): {target_id} -> {source_id}{label_info}")
    
    def _extract_arrow_info(self, style: str) -> Dict[str, Any]:
        """Extract arrow information from style string"""
        arrow_info = {}
        
        if 'startArrow=' in style:
            start_arrow = style.split('startArrow=')[1].split(';')[0]
            arrow_info['startArrow'] = start_arrow
            
        if 'endArrow=' in style:
            end_arrow = style.split('endArrow=')[1].split(';')[0]
            arrow_info['endArrow'] = end_arrow
            
        if 'startFill=' in style:
            start_fill = style.split('startFill=')[1].split(';')[0]
            arrow_info['startFill'] = start_fill
            
        if 'endFill=' in style:
            end_fill = style.split('endFill=')[1].split(';')[0]
            arrow_info['endFill'] = end_fill
            
        return arrow_info
    
    def _process_custom_objects(self, root: ET.Element):
        """Process UserObject and Object elements"""
        # Process UserObjects
        user_objects = root.findall('.//UserObject')
        for user_obj in user_objects:
            cell = user_obj.find('mxCell')
            if cell is not None and cell.get('vertex') == '1':
                # Get ID from parent UserObject first, then fallback to mxCell
                cell_id = user_obj.get('id') or cell.get('id')
                if cell_id:
                    label = user_obj.get('label', '')
                    link = user_obj.get('link', '')
                    
                    custom_vars = self.extract_custom_variables(user_obj)
                    if link:
                        custom_vars['link'] = link
                    
                    self.nodes[cell_id] = {
                        'id': cell_id,
                        'label': self.clean_html_content(label),
                        'custom_vars': custom_vars,
                        'type': 'user_object'
                    }
        
        # Process Objects
        objects = root.findall('.//object')
        for obj in objects:
            cell = obj.find('mxCell')
            if cell is not None and cell.get('vertex') == '1':
                # Get ID from parent Object first, then fallback to mxCell
                cell_id = obj.get('id') or cell.get('id')
                if cell_id:
                    label = obj.get('label', '')
                    
                    custom_vars = self.extract_custom_variables(obj)
                    
                    self.nodes[cell_id] = {
                        'id': cell_id,
                        'label': self.clean_html_content(label),
                        'custom_vars': custom_vars,
                        'type': 'object'
                    }
    
    def _build_d3dag_data(self) -> Dict[str, Any]:
        """Build the final D3DAG data structure"""
        # Filter out nodes that don't have labels or are empty
        filtered_nodes = {}
        for node_id, node_data in self.nodes.items():
            if node_data['label'] or node_data['custom_vars']:
                filtered_nodes[node_id] = node_data
        
        # Filter edges to only include those connecting existing nodes
        filtered_edges = []
        for edge in self.edges:
            if edge['source'] in filtered_nodes and edge['target'] in filtered_nodes:
                filtered_edges.append(edge)
        
        return {
            'diagram_name': self.diagram_name,
            'nodes': list(filtered_nodes.values()),
            'edges': filtered_edges,
            'metadata': {
                'total_nodes': len(filtered_nodes),
                'total_edges': len(filtered_edges),
                'source_file': os.path.basename(self.xml_file_path)
            }
        }
    
    def save_json(self, output_file: str = None):
        """Save the parsed data as JSON"""
        if output_file is None:
            base_name = os.path.splitext(os.path.basename(self.xml_file_path))[0]
            output_file = f"{base_name}_d3dag.json"
        
        data = self.parse_xml()
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        print(f"[OK] D3DAG data saved to: {output_file}")
        return output_file
    
    def print_summary(self):
        """Print a summary of the parsed data"""
        data = self.parse_xml()
        
        print(f"\nDiagram: {data['diagram_name']}")
        print(f"Source: {data['metadata']['source_file']}")
        print(f"Nodes: {data['metadata']['total_nodes']}")
        print(f"Edges: {data['metadata']['total_edges']}")
        
        print(f"\nNodes:")
        for node in data['nodes']:
            print(f"  - {node['id']}: {node['label'][:50]}{'...' if len(node['label']) > 50 else ''}")
            if node['custom_vars']:
                for key, value in node['custom_vars'].items():
                    print(f"    * {key}: {value}")
        
        print(f"\nRelationships:")
        for edge in data['edges']:
            source_label = next((n['label'] for n in data['nodes'] if n['id'] == edge['source']), edge['source'])
            target_label = next((n['label'] for n in data['nodes'] if n['id'] == edge['target']), edge['target'])
            print(f"  - {source_label} -> {target_label}")


def create_d3dag_visualization(json_file: str):
    """Create a D3DAG visualization from the JSON data"""
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Generate HTML with D3DAG visualization
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <title>D3DAG Visualization - {data['diagram_name']}</title>
    <script src="https://d3js.org/d3.v7.min.js"></script>
    <style>
        body {{
            font-family: Arial, sans-serif;
            margin: 20px;
            background-color: #f5f5f5;
        }}
        .container {{
            background-color: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .node {{
            cursor: pointer;
        }}
        .node circle {{
            fill: #69b3a2;
            stroke: #333;
            stroke-width: 2px;
        }}
        .node text {{
            font-size: 12px;
            font-family: Arial, sans-serif;
            text-anchor: middle;
            dy: 0.35em;
        }}
        .link {{
            fill: none;
            stroke: #999;
            stroke-width: 2px;
        }}
        .tooltip {{
            position: absolute;
            padding: 10px;
            background: rgba(0, 0, 0, 0.8);
            color: white;
            border-radius: 4px;
            font-size: 12px;
            pointer-events: none;
            opacity: 0;
            transition: opacity 0.3s;
        }}
        .info {{
            margin-bottom: 20px;
            padding: 15px;
            background-color: #e8f4f8;
            border-radius: 4px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🎯 D3DAG Visualization</h1>
        <div class="info">
            <h3>📊 {data['diagram_name']}</h3>
            <p><strong>Source:</strong> {data['metadata']['source_file']}</p>
            <p><strong>Nodes:</strong> {data['metadata']['total_nodes']} | <strong>Relationships:</strong> {data['metadata']['total_edges']}</p>
        </div>
        <div id="visualization"></div>
    </div>
    
    <div class="tooltip" id="tooltip"></div>

    <script>
        const data = {json.dumps(data)};
        
        // Set up SVG
        const width = 800;
        const height = 600;
        const svg = d3.select("#visualization")
            .append("svg")
            .attr("width", width)
            .attr("height", height);
        
        // Create tooltip
        const tooltip = d3.select("#tooltip");
        
        // Create simulation
        const simulation = d3.forceSimulation(data.nodes)
            .force("link", d3.forceLink(data.edges).id(d => d.id).distance(100))
            .force("charge", d3.forceManyBody().strength(-300))
            .force("center", d3.forceCenter(width / 2, height / 2));
        
        // Create links
        const link = svg.append("g")
            .selectAll("line")
            .data(data.edges)
            .enter().append("line")
            .attr("class", "link")
            .attr("stroke-width", 2)
            .attr("marker-end", function(d) {{
                // Add arrow markers for edges that have arrow information
                if (d.custom_vars && (d.custom_vars.startArrow || d.custom_vars.endArrow)) {{
                    return "url(#arrowhead)";
                }}
                return null;
            }});
        
        // Create edge labels
        const edgeLabels = svg.append("g")
            .selectAll("text")
            .data(data.edges.filter(d => d.label))
            .enter().append("text")
            .attr("class", "edge-label")
            .attr("text-anchor", "middle")
            .attr("dy", -5)
            .style("font-size", "10px")
            .style("fill", "#333")
            .style("background", "white")
            .style("padding", "2px")
            .text(d => d.label);
        
        // Define arrow marker
        const defs = svg.append("defs");
        defs.append("marker")
            .attr("id", "arrowhead")
            .attr("viewBox", "0 -5 10 10")
            .attr("refX", 25)
            .attr("refY", 0)
            .attr("orient", "auto")
            .attr("markerWidth", 6)
            .attr("markerHeight", 6)
            .attr("xoverflow", "visible")
            .append("svg:path")
            .attr("d", "M 0,-5 L 10 ,0 L 0,5")
            .attr("fill", "#999")
            .style("stroke", "none");
        
        // Create nodes
        const node = svg.append("g")
            .selectAll("g")
            .data(data.nodes)
            .enter().append("g")
            .attr("class", "node")
            .call(d3.drag()
                .on("start", dragstarted)
                .on("drag", dragged)
                .on("end", dragended));
        
        // Add circles to nodes
        node.append("circle")
            .attr("r", 20)
            .on("mouseover", function(event, d) {{
                tooltip.style("opacity", 1);
                let tooltipContent = `<strong>${{d.label}}</strong><br/>ID: ${{d.id}}<br/>Type: ${{d.type}}`;
                if (d.custom_vars && Object.keys(d.custom_vars).length > 0) {{
                    tooltipContent += "<br/><br/>Custom Variables:";
                    for (const [key, value] of Object.entries(d.custom_vars)) {{
                        tooltipContent += `<br/>• ${{key}}: ${{value}}`;
                    }}
                }}
                tooltip.html(tooltipContent);
            }})
            .on("mousemove", function(event) {{
                tooltip.style("left", (event.pageX + 10) + "px")
                       .style("top", (event.pageY - 10) + "px");
            }})
            .on("mouseout", function() {{
                tooltip.style("opacity", 0);
            }});
        
        // Add text to nodes
        node.append("text")
            .attr("dy", 0.35)
            .attr("text-anchor", "middle")
            .style("font-size", "10px")
            .style("font-weight", "bold")
            .text(d => d.label.length > 15 ? d.label.substring(0, 15) + "..." : d.label);
        
        // Update positions on simulation tick
        simulation.on("tick", () => {{
            link
                .attr("x1", d => d.source.x)
                .attr("y1", d => d.source.y)
                .attr("x2", d => d.target.x)
                .attr("y2", d => d.target.y);
            
            node
                .attr("transform", d => `translate(${{d.x}},${{d.y}})`);
            
            // Position edge labels at midpoint of edges
            edgeLabels
                .attr("x", d => (d.source.x + d.target.x) / 2)
                .attr("y", d => (d.source.y + d.target.y) / 2);
        }});
        
        // Drag functions
        function dragstarted(event, d) {{
            if (!event.active) simulation.alphaTarget(0.3).restart();
            d.fx = d.x;
            d.fy = d.y;
        }}
        
        function dragged(event, d) {{
            d.fx = event.x;
            d.fy = event.y;
        }}
        
        function dragended(event, d) {{
            if (!event.active) simulation.alphaTarget(0);
            d.fx = null;
            d.fy = null;
        }}
    </script>
</body>
</html>"""
        
        # Save HTML file
        html_file = json_file.replace('.json', '.html')
        with open(html_file, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        print(f"[OK] D3DAG visualization saved to: {html_file}")
        return html_file
        
    except Exception as e:
        print(f"[ERROR] Error creating visualization: {e}")
        return None


def main():
    """Main function to handle command line usage"""
    if len(sys.argv) != 2:
        print("Usage: python drawio_to_d3dag.py <xml_file>")
        print("Example: python drawio_to_d3dag.py JobFinder.drawio.xml")
        sys.exit(1)
    
    xml_file = sys.argv[1]
    
    if not os.path.exists(xml_file):
        print(f"[ERROR] File not found: {xml_file}")
        sys.exit(1)
    
    print(f"Processing: {xml_file}")
    
    # Convert XML to D3DAG
    converter = DrawioToD3DAGConverter(xml_file)
    
    # Print summary
    converter.print_summary()
    
    # Save JSON
    json_file = converter.save_json()
    
    # Create visualization
    html_file = create_d3dag_visualization(json_file)
    
    if html_file:
        print(f"\nConversion complete!")
        print(f"JSON data: {json_file}")
        print(f"Visualization: {html_file}")
        print(f"\nOpen {html_file} in your browser to view the D3DAG visualization!")


if __name__ == "__main__":
    main()
