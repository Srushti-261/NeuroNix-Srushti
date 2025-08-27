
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

@app.route('/api/emissions/calculate', methods=['POST'])
def calculate_emissions():
    """Calculate carbon emissions for a fire emergency."""
    try:
        data = request.get_json()
        
        emission_estimate = engine.calculate_carbon_emissions(
            emergency_id=data['emergency_id'],
            fire_duration_hours=data['fire_duration_hours'],
            affected_area_hectares=data['affected_area_hectares'],
            vegetation_type=data.get('vegetation_type', 'forest')
        )
        
        # Get long-term impact prediction
        long_term_impact = engine.predict_long_term_impact(emission_estimate)
        
        response_data = {
            "emission_estimate": {
                "emergency_id": emission_estimate.emergency_id,
                "co2_released_tons": emission_estimate.co2_released_tons,
                "affected_area_hectares": emission_estimate.affected_area_hectares,
                "vegetation_type": emission_estimate.vegetation_type,
                "fire_duration_hours": emission_estimate.fire_duration_hours
            },
            "environmental_impact": {
                "co2_emissions_kg": emission_estimate.environmental_impact.co2_emissions_kg,
                "air_quality_impact": emission_estimate.environmental_impact.air_quality_impact,
                "soil_contamination_risk": emission_estimate.environmental_impact.soil_contamination_risk,
                "water_pollution_risk": emission_estimate.environmental_impact.water_pollution_risk,
                "biodiversity_loss_estimate": emission_estimate.environmental_impact.biodiversity_loss_estimate,
                "recovery_time_months": emission_estimate.environmental_impact.recovery_time_months
            },
            "long_term_prediction": long_term_impact
        }
        
        return jsonify({"status": "success", "data": response_data}), 201
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 400

@app.route('/api/emissions/summary', methods=['GET'])
def get_emissions_summary():
    """Get summary of all carbon emissions."""
    try:
        summary = engine.get_total_emissions_summary()
        return jsonify({"status": "success", "data": summary}), 200
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

@app.route('/api/emissions', methods=['GET'])
def get_all_emissions():
    """Get all carbon emission records."""
    try:
        emissions_data = []
        for emission in engine.carbon_emissions:
            emissions_data.append({
                "emergency_id": emission.emergency_id,
                "co2_released_tons": emission.co2_released_tons,
                "affected_area_hectares": emission.affected_area_hectares,
                "vegetation_type": emission.vegetation_type,
                "fire_duration_hours": emission.fire_duration_hours,
                "environmental_impact": {
                    "co2_emissions_kg": emission.environmental_impact.co2_emissions_kg,
                    "air_quality_impact": emission.environmental_impact.air_quality_impact,
                    "soil_contamination_risk": emission.environmental_impact.soil_contamination_risk,
                    "water_pollution_risk": emission.environmental_impact.water_pollution_risk,
                    "biodiversity_loss_estimate": emission.environmental_impact.biodiversity_loss_estimate,
                    "recovery_time_months": emission.environmental_impact.recovery_time_months
                },
                "timestamp": emission.timestamp
            })
        
        return jsonify({"status": "success", "data": emissions_data}), 200
    
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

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
