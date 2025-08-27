
from flask import Flask, request, jsonify
from resource_optimization_engine import (
    ResourceOptimizationEngine, Resource, Emergency, ResourceType
)
import json
from datetime import datetime

app = Flask(__name__)
engine = ResourceOptimizationEngine()

@app.route('/api/resources', methods=['POST'])
def add_resource():
    """Add a new resource to the system."""
    try:
        data = request.get_json()
        
        resource = Resource(
            id=data['id'],
            type=ResourceType(data['type']),
            location=(data['latitude'], data['longitude']),
            capacity=data['capacity'],
            availability=data.get('availability', True),
            response_time_factor=data.get('response_time_factor', 1.0)
        )
        
        engine.add_resource(resource)
        return jsonify({"status": "success", "message": "Resource added successfully"}), 201
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400

@app.route('/api/resources', methods=['GET'])
def get_resources():
    """Get all resources in the system."""
    try:
        resources_data = []
        for resource in engine.resources:
            resources_data.append({
                "id": resource.id,
                "type": resource.type.value,
                "location": resource.location,
                "capacity": resource.capacity,
                "availability": resource.availability,
                "response_time_factor": resource.response_time_factor
            })
        
        return jsonify({"status": "success", "data": resources_data}), 200
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/emergencies', methods=['POST'])
def add_emergency():
    """Register a new emergency."""
    try:
        data = request.get_json()
        
        # Parse resource requirements
        requirements = {}
        for req_type, count in data['resource_requirements'].items():
            requirements[ResourceType(req_type)] = count
        
        emergency = Emergency(
            id=data['id'],
            location=(data['latitude'], data['longitude']),
            severity=data['severity'],
            resource_requirements=requirements,
            timestamp=data.get('timestamp', datetime.now().timestamp()),
            description=data.get('description', '')
        )
        
        engine.add_emergency(emergency)
        return jsonify({"status": "success", "message": "Emergency registered successfully"}), 201
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400

@app.route('/api/emergencies', methods=['GET'])
def get_emergencies():
    """Get all active emergencies."""
    try:
        emergencies_data = []
        for emergency in engine.active_emergencies:
            emergencies_data.append({
                "id": emergency.id,
                "location": emergency.location,
                "severity": emergency.severity,
                "resource_requirements": {rt.value: count for rt, count in emergency.resource_requirements.items()},
                "timestamp": emergency.timestamp,
                "description": emergency.description
            })
        
        return jsonify({"status": "success", "data": emergencies_data}), 200
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/optimize', methods=['GET'])
def get_optimization():
    """Get optimal deployment suggestions for all emergencies."""
    try:
        summary = engine.get_deployment_summary()
        deployments = engine.optimize_all_deployments()
        
        # Format deployment suggestions
        formatted_deployments = {}
        for emergency_id, suggestions in deployments.items():
            formatted_deployments[emergency_id] = [
                {
                    "resource_id": s.resource_id,
                    "resource_type": s.resource_type.value,
                    "estimated_response_time": round(s.estimated_response_time, 2),
                    "effectiveness_score": round(s.effectiveness_score, 3),
                    "deployment_priority": s.deployment_priority
                }
                for s in suggestions
            ]
        
        return jsonify({
            "status": "success",
            "summary": summary,
            "deployment_suggestions": formatted_deployments
        }), 200
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/deploy', methods=['POST'])
def deploy_resource():
    """Deploy a resource to an emergency."""
    try:
        data = request.get_json()
        success = engine.deploy_resource(data['resource_id'], data['emergency_id'])
        
        if success:
            return jsonify({"status": "success", "message": "Resource deployed successfully"}), 200
        else:
            return jsonify({"status": "error", "message": "Failed to deploy resource"}), 400
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400

@app.route('/api/release', methods=['POST'])
def release_resource():
    """Release a resource back to available pool."""
    try:
        data = request.get_json()
        success = engine.release_resource(data['resource_id'])
        
        if success:
            return jsonify({"status": "success", "message": "Resource released successfully"}), 200
        else:
            return jsonify({"status": "error", "message": "Failed to release resource"}), 400
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "Resource Optimization Engine",
        "timestamp": datetime.now().isoformat()
    }), 200

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
