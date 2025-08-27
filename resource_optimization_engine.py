
import math
import numpy as np
from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
from enum import Enum
import json
from datetime import datetime, timedelta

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

@dataclass
class EnvironmentalImpact:
    co2_emissions_kg: float
    air_quality_impact: float  # 0-10 scale
    soil_contamination_risk: float  # 0-10 scale
    water_pollution_risk: float  # 0-10 scale
    biodiversity_loss_estimate: float  # 0-10 scale
    recovery_time_months: int

@dataclass
class CarbonEmissionEstimate:
    emergency_id: str
    fire_duration_hours: float
    affected_area_hectares: float
    vegetation_type: str
    co2_released_tons: float
    environmental_impact: EnvironmentalImpact
    timestamp: float

class ResourceOptimizationEngine:
    def __init__(self):
        self.resources: List[Resource] = []
        self.active_emergencies: List[Emergency] = []
        self.deployment_history: List[DeploymentSuggestion] = []
        self.carbon_emissions: List[CarbonEmissionEstimate] = []
        
        # Carbon emission factors per vegetation type (tons CO2 per hectare per hour)
        self.emission_factors = {
            "forest": 12.5,
            "grassland": 3.2,
            "shrubland": 6.8,
            "agricultural": 4.1,
            "urban": 2.3,
            "wetland": 8.9
        }
    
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
    
    def calculate_carbon_emissions(self, emergency_id: str, fire_duration_hours: float, 
                                 affected_area_hectares: float, vegetation_type: str = "forest") -> CarbonEmissionEstimate:
        """Calculate carbon emissions and environmental impact for a fire emergency."""
        
        # Get emission factor for vegetation type
        emission_factor = self.emission_factors.get(vegetation_type.lower(), 8.0)  # Default to mixed vegetation
        
        # Calculate total CO2 released
        co2_released_tons = fire_duration_hours * affected_area_hectares * emission_factor
        
        # Calculate environmental impact metrics
        # Air quality impact increases with emissions and duration
        air_quality_impact = min(10.0, (co2_released_tons / 100) + (fire_duration_hours / 10))
        
        # Soil contamination depends on fire intensity and duration
        soil_contamination_risk = min(10.0, (fire_duration_hours / 24) * 3 + (affected_area_hectares / 50))
        
        # Water pollution risk from ash and runoff
        water_pollution_risk = min(10.0, (affected_area_hectares / 100) * 4)
        
        # Biodiversity loss estimate
        biodiversity_multipliers = {
            "forest": 8.5,
            "wetland": 9.2,
            "grassland": 4.0,
            "shrubland": 6.0,
            "agricultural": 2.5,
            "urban": 1.5
        }
        biodiversity_loss = min(10.0, (affected_area_hectares / 50) * biodiversity_multipliers.get(vegetation_type.lower(), 5.0))
        
        # Recovery time estimation (months)
        recovery_multipliers = {
            "forest": 36,
            "wetland": 48,
            "grassland": 12,
            "shrubland": 24,
            "agricultural": 6,
            "urban": 3
        }
        base_recovery = recovery_multipliers.get(vegetation_type.lower(), 24)
        intensity_factor = min(3.0, fire_duration_hours / 24)
        recovery_time_months = int(base_recovery * intensity_factor)
        
        environmental_impact = EnvironmentalImpact(
            co2_emissions_kg=co2_released_tons * 1000,
            air_quality_impact=air_quality_impact,
            soil_contamination_risk=soil_contamination_risk,
            water_pollution_risk=water_pollution_risk,
            biodiversity_loss_estimate=biodiversity_loss,
            recovery_time_months=recovery_time_months
        )
        
        emission_estimate = CarbonEmissionEstimate(
            emergency_id=emergency_id,
            fire_duration_hours=fire_duration_hours,
            affected_area_hectares=affected_area_hectares,
            vegetation_type=vegetation_type,
            co2_released_tons=co2_released_tons,
            environmental_impact=environmental_impact,
            timestamp=datetime.now().timestamp()
        )
        
        self.carbon_emissions.append(emission_estimate)
        return emission_estimate
    
    def predict_long_term_impact(self, emission_estimate: CarbonEmissionEstimate) -> Dict:
        """Predict long-term ecological impact based on emission estimates."""
        
        impact = emission_estimate.environmental_impact
        
        # Species recovery timeline prediction
        species_recovery = {
            "small_mammals": max(6, impact.recovery_time_months // 3),
            "birds": max(12, impact.recovery_time_months // 2),
            "large_mammals": impact.recovery_time_months,
            "vegetation": int(impact.recovery_time_months * 1.5),
            "soil_ecosystem": int(impact.recovery_time_months * 2)
        }
        
        # Biodiversity impact assessment
        biodiversity_impact = {
            "habitat_loss_percentage": min(100, impact.biodiversity_loss_estimate * 10),
            "species_displacement_count": int(emission_estimate.affected_area_hectares * impact.biodiversity_loss_estimate * 2),
            "endemic_species_risk": "High" if impact.biodiversity_loss_estimate > 7 else "Medium" if impact.biodiversity_loss_estimate > 4 else "Low"
        }
        
        # Carbon sequestration loss
        annual_sequestration_loss = emission_estimate.affected_area_hectares * 2.3  # Average tons CO2/hectare/year
        total_sequestration_loss = annual_sequestration_loss * (impact.recovery_time_months / 12)
        
        # Economic impact estimation (rough)
        carbon_price_per_ton = 50  # USD per ton CO2
        economic_impact = {
            "immediate_carbon_cost_usd": emission_estimate.co2_released_tons * carbon_price_per_ton,
            "lost_sequestration_value_usd": total_sequestration_loss * carbon_price_per_ton,
            "restoration_cost_estimate_usd": emission_estimate.affected_area_hectares * 3000  # $3000/hectare restoration
        }
        
        return {
            "emission_data": {
                "co2_released_tons": emission_estimate.co2_released_tons,
                "affected_area_hectares": emission_estimate.affected_area_hectares,
                "vegetation_type": emission_estimate.vegetation_type
            },
            "environmental_metrics": {
                "air_quality_impact": impact.air_quality_impact,
                "soil_contamination_risk": impact.soil_contamination_risk,
                "water_pollution_risk": impact.water_pollution_risk,
                "biodiversity_loss_estimate": impact.biodiversity_loss_estimate
            },
            "recovery_timeline": species_recovery,
            "biodiversity_impact": biodiversity_impact,
            "carbon_impact": {
                "immediate_release_tons": emission_estimate.co2_released_tons,
                "annual_sequestration_loss_tons": annual_sequestration_loss,
                "total_sequestration_loss_tons": total_sequestration_loss
            },
            "economic_impact": economic_impact,
            "recovery_time_months": impact.recovery_time_months
        }
    
    def get_total_emissions_summary(self) -> Dict:
        """Get summary of all carbon emissions tracked."""
        if not self.carbon_emissions:
            return {"total_emissions": 0, "active_fires": 0, "environmental_alerts": []}
        
        total_co2 = sum(e.co2_released_tons for e in self.carbon_emissions)
        total_area = sum(e.affected_area_hectares for e in self.carbon_emissions)
        
        # Environmental alerts
        alerts = []
        for emission in self.carbon_emissions:
            if emission.environmental_impact.air_quality_impact > 7:
                alerts.append(f"High air quality impact from {emission.emergency_id}")
            if emission.environmental_impact.biodiversity_loss_estimate > 8:
                alerts.append(f"Critical biodiversity threat from {emission.emergency_id}")
            if emission.co2_released_tons > 1000:
                alerts.append(f"Major carbon emission event: {emission.co2_released_tons:.1f} tons CO2 from {emission.emergency_id}")
        
        return {
            "total_emissions_tons": round(total_co2, 2),
            "total_affected_area_hectares": round(total_area, 2),
            "active_emission_events": len(self.carbon_emissions),
            "environmental_alerts": alerts,
            "average_impact_score": round(np.mean([e.environmental_impact.biodiversity_loss_estimate for e in self.carbon_emissions]), 2)
        }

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
