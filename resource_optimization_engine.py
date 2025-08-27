
import math
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import json

class ResourceType(Enum):
    FIREFIGHTER = "firefighter"
    WATER_TANK = "water_tank"
    DRONE = "drone"
    HELICOPTER = "helicopter"

@dataclass
class Resource:
    id: str
    type: ResourceType
    location: Tuple[float, float]  # (latitude, longitude)
    capacity: int
    availability: bool = True
    response_time_factor: float = 1.0  # multiplier for response time calculation

@dataclass
class Emergency:
    id: str
    location: Tuple[float, float]
    severity: int  # 1-10 scale
    resource_requirements: Dict[ResourceType, int]
    timestamp: float
    description: str = ""

@dataclass
class DeploymentSuggestion:
    emergency_id: str
    resource_id: str
    resource_type: ResourceType
    estimated_response_time: float
    effectiveness_score: float
    deployment_priority: int

class ResourceOptimizationEngine:
    def __init__(self):
        self.resources: List[Resource] = []
        self.active_emergencies: List[Emergency] = []
        self.deployment_history: List[DeploymentSuggestion] = []
    
    def add_resource(self, resource: Resource) -> None:
        """Add a resource to the available pool."""
        self.resources.append(resource)
    
    def add_emergency(self, emergency: Emergency) -> None:
        """Register a new emergency."""
        self.active_emergencies.append(emergency)
    
    def calculate_distance(self, point1: Tuple[float, float], point2: Tuple[float, float]) -> float:
        """Calculate distance between two geographic points using Haversine formula."""
        lat1, lon1 = math.radians(point1[0]), math.radians(point1[1])
        lat2, lon2 = math.radians(point2[0]), math.radians(point2[1])
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Earth's radius in kilometers
        return 6371 * c
    
    def calculate_response_time(self, resource: Resource, emergency: Emergency) -> float:
        """Calculate estimated response time for a resource to reach an emergency."""
        distance = self.calculate_distance(resource.location, emergency.location)
        
        # Base speed factors for different resource types (km/h)
        speed_factors = {
            ResourceType.FIREFIGHTER: 60,  # Fire truck speed
            ResourceType.WATER_TANK: 50,   # Water tank truck speed
            ResourceType.DRONE: 80,        # Drone speed
            ResourceType.HELICOPTER: 150   # Helicopter speed
        }
        
        base_time = distance / speed_factors[resource.type]
        return base_time * resource.response_time_factor
    
    def calculate_effectiveness_score(self, resource: Resource, emergency: Emergency) -> float:
        """Calculate effectiveness score based on resource type, emergency severity, and distance."""
        distance = self.calculate_distance(resource.location, emergency.location)
        
        # Resource effectiveness multipliers for different emergency types
        effectiveness_multipliers = {
            ResourceType.FIREFIGHTER: 1.0,
            ResourceType.WATER_TANK: 0.9,
            ResourceType.DRONE: 0.7,      # Good for reconnaissance
            ResourceType.HELICOPTER: 0.8   # Good for evacuation/aerial support
        }
        
        # Calculate base effectiveness
        base_effectiveness = effectiveness_multipliers[resource.type]
        
        # Factor in emergency severity (higher severity needs more effective resources)
        severity_factor = emergency.severity / 10.0
        
        # Factor in distance (closer is more effective)
        distance_factor = max(0.1, 1.0 - (distance / 100.0))  # Normalize to 100km max
        
        # Factor in resource capacity
        capacity_factor = min(1.0, resource.capacity / 100.0)  # Normalize capacity
        
        return base_effectiveness * severity_factor * distance_factor * capacity_factor
    
    def get_optimal_deployments(self, emergency: Emergency) -> List[DeploymentSuggestion]:
        """Get optimal resource deployment suggestions for an emergency."""
        suggestions = []
        
        # Filter available resources
        available_resources = [r for r in self.resources if r.availability]
        
        for resource in available_resources:
            response_time = self.calculate_response_time(resource, emergency)
            effectiveness = self.calculate_effectiveness_score(resource, emergency)
            
            # Calculate priority score (higher is better)
            priority_score = effectiveness / (response_time + 0.1)  # Avoid division by zero
            
            suggestion = DeploymentSuggestion(
                emergency_id=emergency.id,
                resource_id=resource.id,
                resource_type=resource.type,
                estimated_response_time=response_time,
                effectiveness_score=effectiveness,
                deployment_priority=int(priority_score * 100)
            )
            
            suggestions.append(suggestion)
        
        # Sort by priority score (descending)
        suggestions.sort(key=lambda x: x.deployment_priority, reverse=True)
        
        return suggestions
    
    def optimize_all_deployments(self) -> Dict[str, List[DeploymentSuggestion]]:
        """Optimize resource deployment for all active emergencies."""
        all_suggestions = {}
        
        # Sort emergencies by severity (highest first)
        sorted_emergencies = sorted(self.active_emergencies, 
                                  key=lambda x: x.severity, reverse=True)
        
        allocated_resources = set()
        
        for emergency in sorted_emergencies:
            suggestions = self.get_optimal_deployments(emergency)
            
            # Filter out already allocated resources for this optimization round
            available_suggestions = [s for s in suggestions 
                                   if s.resource_id not in allocated_resources]
            
            # Select top suggestions based on requirements
            selected_suggestions = []
            for resource_type, required_count in emergency.resource_requirements.items():
                type_suggestions = [s for s in available_suggestions 
                                  if s.resource_type == resource_type]
                
                # Take the top required_count suggestions of this type
                for i in range(min(required_count, len(type_suggestions))):
                    selected_suggestions.append(type_suggestions[i])
                    allocated_resources.add(type_suggestions[i].resource_id)
            
            all_suggestions[emergency.id] = selected_suggestions
        
        return all_suggestions
    
    def get_deployment_summary(self) -> Dict:
        """Get a summary of current deployment recommendations."""
        deployments = self.optimize_all_deployments()
        
        summary = {
            "total_emergencies": len(self.active_emergencies),
            "total_resources": len(self.resources),
            "available_resources": len([r for r in self.resources if r.availability]),
            "deployments": {}
        }
        
        for emergency_id, suggestions in deployments.items():
            emergency = next(e for e in self.active_emergencies if e.id == emergency_id)
            
            avg_response_time = np.mean([s.estimated_response_time for s in suggestions]) if suggestions else 0
            total_effectiveness = sum([s.effectiveness_score for s in suggestions])
            
            summary["deployments"][emergency_id] = {
                "emergency_severity": emergency.severity,
                "emergency_location": emergency.location,
                "suggested_resources": len(suggestions),
                "average_response_time": round(avg_response_time, 2),
                "total_effectiveness_score": round(total_effectiveness, 2),
                "resource_breakdown": {
                    resource_type.value: len([s for s in suggestions if s.resource_type == resource_type])
                    for resource_type in ResourceType
                }
            }
        
        return summary
    
    def deploy_resource(self, resource_id: str, emergency_id: str) -> bool:
        """Mark a resource as deployed to an emergency."""
        resource = next((r for r in self.resources if r.id == resource_id), None)
        if resource and resource.availability:
            resource.availability = False
            return True
        return False
    
    def release_resource(self, resource_id: str) -> bool:
        """Mark a resource as available again."""
        resource = next((r for r in self.resources if r.id == resource_id), None)
        if resource:
            resource.availability = True
            return True
        return False

# Example usage and testing functions
def create_sample_scenario():
    """Create a sample scenario for testing."""
    engine = ResourceOptimizationEngine()
    
    # Add sample resources
    resources = [
        Resource("FF001", ResourceType.FIREFIGHTER, (40.7589, -73.9851), 50),  # NYC
        Resource("FF002", ResourceType.FIREFIGHTER, (40.7505, -73.9934), 50),  # NYC
        Resource("WT001", ResourceType.WATER_TANK, (40.7614, -73.9776), 5000), # NYC
        Resource("DR001", ResourceType.DRONE, (40.7505, -73.9934), 1),         # NYC
        Resource("HE001", ResourceType.HELICOPTER, (40.7282, -74.0776), 20),   # NYC
    ]
    
    for resource in resources:
        engine.add_resource(resource)
    
    # Add sample emergencies
    emergencies = [
        Emergency(
            "EMG001", 
            (40.7580, -73.9855),  # Near Times Square
            8, 
            {ResourceType.FIREFIGHTER: 2, ResourceType.WATER_TANK: 1},
            1640995200.0,
            "High-rise building fire"
        ),
        Emergency(
            "EMG002",
            (40.7505, -73.9900),  # Near Wall Street
            6,
            {ResourceType.FIREFIGHTER: 1, ResourceType.DRONE: 1},
            1640995300.0,
            "Vehicle accident with potential fire"
        )
    ]
    
    for emergency in emergencies:
        engine.add_emergency(emergency)
    
    return engine

if __name__ == "__main__":
    # Test the engine
    engine = create_sample_scenario()
    summary = engine.get_deployment_summary()
    print("Deployment Summary:")
    print(json.dumps(summary, indent=2))
