"""
Web server module for the file organizer UI.
"""

import json
import os
from pathlib import Path
from typing import Dict, Any

from flask import Flask, render_template_string, jsonify, request
from flask_cors import CORS

from logger import logger


def createApp(organizer=None):
    """Create and configure the Flask application."""
    app = Flask(__name__)
    CORS(app)
    
    # Store organizer reference
    app.organizer = organizer
    
    @app.route('/')
    def index():
        """Serve the main UI page."""
        return render_template_string(HTML_TEMPLATE)
    
    @app.route('/api/status')
    def getStatus():
        """Get current organization status."""
        if not app.organizer:
            return jsonify({"error": "Organizer not initialized"}), 500
        
        return jsonify({
            "is_running": app.organizer.is_running,
            "current_file": app.organizer.current_file,
            "progress": app.organizer.progress_percentage,
            "stats": app.organizer.stats
        })
    
    @app.route('/api/file-tree')
    def getFileTree():
        """Get file tree structure."""
        tree_type = request.args.get('type', 'current')
        
        if not app.organizer:
            return jsonify({"error": "Organizer not initialized"}), 500
        
        try:
            if tree_type == 'initial':
                state_data = app.organizer.db.loadState('initial')
            else:
                # Build current tree from filesystem
                state_data = {
                    "files": app.organizer.db.captureDirectoryState(
                        app.organizer.base_path, max_depth=3
                    )
                }
            
            if not state_data:
                return jsonify({"error": "No state data available"}), 404
            
            # Convert to tree structure
            tree = buildFileTree(state_data['files'])
            return jsonify(tree)
            
        except Exception as e:
            logger.error(f"Error getting file tree: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/logs')
    def getLogs():
        """Get recent log entries."""
        try:
            log_file = Path('logs') / 'actions.log'
            if not log_file.exists():
                return jsonify({"logs": []})
            
            # Read last 100 lines
            with open(log_file, 'r') as f:
                lines = f.readlines()
                recent_logs = lines[-100:] if len(lines) > 100 else lines
            
            return jsonify({"logs": recent_logs})
            
        except Exception as e:
            logger.error(f"Error reading logs: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    @app.route('/api/revert', methods=['POST'])
    def revertChanges():
        """Revert all changes."""
        if not app.organizer:
            return jsonify({"error": "Organizer not initialized"}), 500
        
        if app.organizer.is_running:
            return jsonify({"error": "Organization in progress"}), 400
        
        try:
            moved_count, error_count = app.organizer.revertChanges()
            return jsonify({
                "success": True,
                "moved_count": moved_count,
                "error_count": error_count
            })
        except Exception as e:
            logger.error(f"Error reverting changes: {str(e)}")
            return jsonify({"error": str(e)}), 500
    
    return app


def buildFileTree(files: list) -> Dict[str, Any]:
    """Build a hierarchical tree structure from flat file list."""
    root = {
        "name": "Home",
        "type": "directory",
        "children": {}
    }
    
    for file_info in files:
        path_parts = Path(file_info['path']).parts
        current = root['children']
        
        # Build tree structure
        for i, part in enumerate(path_parts[:-1]):
            if part not in current:
                current[part] = {
                    "name": part,
                    "type": "directory",
                    "children": {}
                }
            current = current[part]['children']
        
        # Add file/final directory
        final_part = path_parts[-1]
        current[final_part] = {
            "name": final_part,
            "type": "file" if file_info.get('is_file') else "directory",
            "size": file_info.get('size', 0),
            "path": file_info['path']
        }
        
        if not file_info.get('is_file'):
            current[final_part]['children'] = {}
    
    # Convert to list format
    def dictToList(node):
        if 'children' in node and node['children']:
            children_list = []
            for child in node['children'].values():
                children_list.append(dictToList(child))
            node['children'] = sorted(children_list, key=lambda x: (x['type'] != 'directory', x['name']))
        return node
    
    return dictToList(root)


# HTML template for the web UI
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>File Organizer</title>
    <style>
        * {
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f5f5;
            color: #333;
            line-height: 1.6;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }
        
        header {
            background: #fff;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        
        h1 {
            color: #2c3e50;
            margin-bottom: 10px;
        }
        
        .status-bar {
            display: flex;
            align-items: center;
            gap: 20px;
            margin-top: 15px;
        }
        
        .status-indicator {
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .status-dot {
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: #e0e0e0;
        }
        
        .status-dot.active {
            background: #4caf50;
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.5; }
            100% { opacity: 1; }
        }
        
        .progress-container {
            background: #fff;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        
        .progress-bar {
            width: 100%;
            height: 30px;
            background: #e0e0e0;
            border-radius: 15px;
            overflow: hidden;
            margin: 10px 0;
        }
        
        .progress-fill {
            height: 100%;
            background: linear-gradient(45deg, #2196f3, #1976d2);
            transition: width 0.3s ease;
            display: flex;
            align-items: center;
            justify-content: center;
            color: white;
            font-weight: bold;
        }
        
        .current-file {
            font-size: 14px;
            color: #666;
            margin-top: 10px;
            word-break: break-all;
        }
        
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 20px;
        }
        
        .stat-card {
            background: #fff;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            text-align: center;
        }
        
        .stat-value {
            font-size: 32px;
            font-weight: bold;
            color: #2196f3;
        }
        
        .stat-label {
            font-size: 14px;
            color: #666;
            margin-top: 5px;
        }
        
        .file-trees {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 20px;
        }
        
        .tree-container {
            background: #fff;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            max-height: 500px;
            overflow-y: auto;
        }
        
        .tree-title {
            font-size: 18px;
            font-weight: bold;
            margin-bottom: 15px;
            color: #2c3e50;
        }
        
        .tree-node {
            margin-left: 20px;
            cursor: pointer;
            user-select: none;
        }
        
        .tree-node.root {
            margin-left: 0;
        }
        
        .node-content {
            display: flex;
            align-items: center;
            padding: 4px 8px;
            border-radius: 4px;
            transition: background 0.2s;
        }
        
        .node-content:hover {
            background: #f0f0f0;
        }
        
        .node-icon {
            margin-right: 8px;
            font-size: 16px;
        }
        
        .folder-icon::before {
            content: "📁";
        }
        
        .folder-icon.open::before {
            content: "📂";
        }
        
        .file-icon::before {
            content: "📄";
        }
        
        .controls {
            background: #fff;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            text-align: center;
        }
        
        .btn {
            background: #2196f3;
            color: white;
            border: none;
            padding: 12px 30px;
            border-radius: 6px;
            font-size: 16px;
            cursor: pointer;
            transition: background 0.3s;
        }
        
        .btn:hover {
            background: #1976d2;
        }
        
        .btn:disabled {
            background: #ccc;
            cursor: not-allowed;
        }
        
        .btn.danger {
            background: #f44336;
        }
        
        .btn.danger:hover {
            background: #d32f2f;
        }
        
        .logs-container {
            background: #fff;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            margin-top: 20px;
        }
        
        .logs-content {
            background: #f5f5f5;
            padding: 15px;
            border-radius: 4px;
            font-family: monospace;
            font-size: 12px;
            max-height: 300px;
            overflow-y: auto;
            white-space: pre-wrap;
        }
        
        @media (max-width: 768px) {
            .file-trees {
                grid-template-columns: 1fr;
            }
            
            .stats-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🗂️ AI File Organizer</h1>
            <div class="status-bar">
                <div class="status-indicator">
                    <div class="status-dot" id="statusDot"></div>
                    <span id="statusText">Idle</span>
                </div>
            </div>
        </header>
        
        <div class="progress-container" id="progressContainer" style="display: none;">
            <h3>Organization Progress</h3>
            <div class="progress-bar">
                <div class="progress-fill" id="progressFill" style="width: 0%">0%</div>
            </div>
            <div class="current-file" id="currentFile"></div>
        </div>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-value" id="filesProcessed">0</div>
                <div class="stat-label">Files Processed</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="filesMoved">0</div>
                <div class="stat-label">Files Moved</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="filesRenamed">0</div>
                <div class="stat-label">Files Renamed</div>
            </div>
            <div class="stat-card">
                <div class="stat-value" id="errors">0</div>
                <div class="stat-label">Errors</div>
            </div>
        </div>
        
        <div class="file-trees">
            <div class="tree-container">
                <div class="tree-title">📊 Initial Structure</div>
                <div id="initialTree"></div>
            </div>
            <div class="tree-container">
                <div class="tree-title">✨ Current Structure</div>
                <div id="currentTree"></div>
            </div>
        </div>
        
        <div class="controls">
            <button class="btn danger" id="revertBtn" onclick="revertChanges()">
                🔄 Revert All Changes
            </button>
        </div>
        
        <div class="logs-container">
            <h3>📋 Recent Activity</h3>
            <div class="logs-content" id="logsContent"></div>
        </div>
    </div>
    
    <script>
        let updateInterval;
        
        // Initialize UI
        document.addEventListener('DOMContentLoaded', () => {
            startUpdates();
            loadFileTrees();
        });
        
        function startUpdates() {
            updateStatus();
            updateLogs();
            updateInterval = setInterval(() => {
                updateStatus();
                updateLogs();
            }, 1000);
        }
        
        async function updateStatus() {
            try {
                const response = await fetch('/api/status');
                const data = await response.json();
                
                // Update status indicator
                const statusDot = document.getElementById('statusDot');
                const statusText = document.getElementById('statusText');
                const progressContainer = document.getElementById('progressContainer');
                
                if (data.is_running) {
                    statusDot.classList.add('active');
                    statusText.textContent = 'Organizing...';
                    progressContainer.style.display = 'block';
                    
                    // Update progress
                    const progressFill = document.getElementById('progressFill');
                    progressFill.style.width = data.progress + '%';
                    progressFill.textContent = data.progress + '%';
                    
                    // Update current file
                    const currentFile = document.getElementById('currentFile');
                    currentFile.textContent = data.current_file ? `Processing: ${data.current_file}` : '';
                } else {
                    statusDot.classList.remove('active');
                    statusText.textContent = 'Idle';
                    progressContainer.style.display = 'none';
                }
                
                // Update stats
                document.getElementById('filesProcessed').textContent = data.stats.files_processed;
                document.getElementById('filesMoved').textContent = data.stats.files_moved;
                document.getElementById('filesRenamed').textContent = data.stats.files_renamed;
                document.getElementById('errors').textContent = data.stats.errors;
                
                // Update button state
                document.getElementById('revertBtn').disabled = data.is_running;
                
            } catch (error) {
                console.error('Error updating status:', error);
            }
        }
        
        async function loadFileTrees() {
            try {
                // Load initial tree
                const initialResponse = await fetch('/api/file-tree?type=initial');
                if (initialResponse.ok) {
                    const initialData = await initialResponse.json();
                    renderTree(initialData, 'initialTree');
                }
                
                // Load current tree
                const currentResponse = await fetch('/api/file-tree?type=current');
                if (currentResponse.ok) {
                    const currentData = await currentResponse.json();
                    renderTree(currentData, 'currentTree');
                }
            } catch (error) {
                console.error('Error loading file trees:', error);
            }
        }
        
        function renderTree(node, containerId, level = 0) {
            const container = level === 0 ? 
                document.getElementById(containerId) : 
                document.createElement('div');
            
            if (level > 0) {
                container.className = 'tree-node';
                if (level === 1) container.classList.add('root');
                
                const nodeContent = document.createElement('div');
                nodeContent.className = 'node-content';
                
                const icon = document.createElement('span');
                icon.className = node.type === 'directory' ? 'node-icon folder-icon' : 'node-icon file-icon';
                
                const name = document.createElement('span');
                name.textContent = node.name;
                
                nodeContent.appendChild(icon);
                nodeContent.appendChild(name);
                container.appendChild(nodeContent);
                
                if (node.type === 'directory' && node.children) {
                    nodeContent.onclick = () => {
                        icon.classList.toggle('open');
                        const childrenContainer = container.querySelector('.children-container');
                        if (childrenContainer) {
                            childrenContainer.style.display = 
                                childrenContainer.style.display === 'none' ? 'block' : 'none';
                        }
                    };
                }
            }
            
            if (node.children && node.children.length > 0) {
                const childrenContainer = document.createElement('div');
                childrenContainer.className = 'children-container';
                
                node.children.forEach(child => {
                    renderTree(child, null, level + 1).forEach(el => {
                        childrenContainer.appendChild(el);
                    });
                });
                
                container.appendChild(childrenContainer);
            }
            
            if (level === 0) {
                container.innerHTML = '';
                renderTree(node, containerId, 1);
                return [];
            }
            
            return [container];
        }
        
        async function updateLogs() {
            try {
                const response = await fetch('/api/logs');
                const data = await response.json();
                
                const logsContent = document.getElementById('logsContent');
                if (data.logs && data.logs.length > 0) {
                    logsContent.textContent = data.logs.slice(-20).join('');
                    logsContent.scrollTop = logsContent.scrollHeight;
                }
            } catch (error) {
                console.error('Error updating logs:', error);
            }
        }
        
        async function revertChanges() {
            if (!confirm('Are you sure you want to revert all changes? This will restore files to their original locations.')) {
                return;
            }
            
            const btn = document.getElementById('revertBtn');
            btn.disabled = true;
            btn.textContent = 'Reverting...';
            
            try {
                const response = await fetch('/api/revert', { method: 'POST' });
                const data = await response.json();
                
                if (data.success) {
                    alert(`Revert complete! ${data.moved_count} files restored.`);
                    loadFileTrees();
                } else {
                    alert('Error: ' + (data.error || 'Unknown error'));
                }
            } catch (error) {
                alert('Error reverting changes: ' + error.message);
            } finally {
                btn.disabled = false;
                btn.textContent = '🔄 Revert All Changes';
            }
        }
    </script>
</body>
</html>
'''
