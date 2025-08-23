#!/usr/bin/env python3
"""
Test the intent detection logic to verify it works correctly
"""

def _determine_intent(query_lower: str) -> str:
    """Determine query intent for test mode"""
    # Check for social/greeting patterns first (exact word matches)
    query_words = query_lower.split()
    print(f"🔧 DEBUG: Intent detection for: '{query_lower}'")
    print(f"🔧 DEBUG: Query words: {query_words}")
    
    if any(word in ['hello', 'hi', 'hey'] for word in query_words):
        print(f"🔧 DEBUG: Detected greeting")
        return 'greeting'
    elif any(word in ['goodbye', 'bye'] for word in query_words):
        print(f"🔧 DEBUG: Detected goodbye")
        return 'goodbye'  
    elif any(word in ['thanks', 'thank', 'thankyou'] for word in query_words):
        print(f"🔧 DEBUG: Detected thanks")
        return 'thanks'
    
    # Fleet-specific intents (substring matches for compound words)
    elif any(word in query_lower for word in ['vehicle', 'truck', 'car', 'van', 'fleet']):
        print(f"🔧 DEBUG: Detected vehicle_inquiry")
        return 'vehicle_inquiry'
    elif any(word in query_lower for word in ['driver', 'operator']):
        print(f"🔧 DEBUG: Detected driver_management")
        return 'driver_management'
    elif any(word in query_lower for word in ['safety', 'compliance']):
        print(f"🔧 DEBUG: Detected safety_compliance")
        return 'safety_compliance'
    elif any(word in query_lower for word in ['maintenance', 'repair']):
        print(f"🔧 DEBUG: Detected maintenance_inquiry")
        return 'maintenance_inquiry'
    elif any(word in query_lower for word in ['fuel', 'gas']):
        print(f"🔧 DEBUG: Detected fuel_management")
        return 'fuel_management'
    elif any(word in query_lower for word in ['route', 'navigation']):
        print(f"🔧 DEBUG: Detected route_planning")
        return 'route_planning'
    else:
        print(f"🔧 DEBUG: Detected general_inquiry")
        return 'general_inquiry'

def _needs_data_lookup(query_lower: str) -> bool:
    """Determine if query needs RAG/KG data lookup"""
    # Simple greetings and social responses don't need data
    query_words = query_lower.split()
    social_words = ['hello', 'hi', 'hey', 'goodbye', 'bye', 'thanks', 'thank', 'please', 'sorry']
    
    print(f"🔧 DEBUG: Data lookup check for: '{query_lower}'")
    print(f"🔧 DEBUG: Query words: {query_words}")
    print(f"🔧 DEBUG: Social words check: {[word for word in query_words if word in social_words]}")
    
    # If query is just social interaction, no data needed
    if len(query_words) <= 3 and any(word in social_words for word in query_words):
        print(f"🔧 DEBUG: Short social query detected - no data needed")
        return False
    
    # Questions about fleet operations need data
    fleet_keywords = [
        'vehicle', 'truck', 'car', 'driver', 'route', 'maintenance', 'fuel', 
        'safety', 'compliance', 'tracking', 'fleet', 'management', 'data',
        'report', 'analytics', 'cost', 'efficiency', 'performance', 'what', 'how', 'when', 'where'
    ]
    
    found_keywords = [keyword for keyword in fleet_keywords if keyword in query_lower]
    print(f"🔧 DEBUG: Fleet keywords found: {found_keywords}")
    
    result = any(keyword in query_lower for keyword in fleet_keywords)
    print(f"🔧 DEBUG: Needs data result: {result}")
    return result

if __name__ == "__main__":
    # Test cases
    test_cases = [
        "Hello",
        "What vehicles are in our fleet?",
        "Hi there",
        "Tell me about driver performance"
    ]
    
    print("Testing Intent Detection Logic")
    print("=" * 50)
    
    for query in test_cases:
        print(f"\n📝 Testing: '{query}'")
        print("-" * 30)
        
        query_lower = query.lower()
        intent = _determine_intent(query_lower)
        needs_data = _needs_data_lookup(query_lower)
        
        print(f"✅ Result: Intent={intent}, Needs Data={needs_data}")
        print()
