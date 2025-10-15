"""
Handles storage and retrieval of candidate data.
Implements data privacy and security best practices.
"""

import json
import os
from datetime import datetime
from typing import Dict, List, Optional
import pandas as pd


class DataHandler:
    """Manages candidate data storage and retrieval"""
    
    def __init__(self, data_dir: str = "data/candidates"):
        """
        Initialize the data handler.
        
        Args:
            data_dir: Directory to store candidate data
        """
        self.data_dir = data_dir
        self._ensure_data_directory()
    
    def _ensure_data_directory(self):
        """Create data directory if it doesn't exist"""
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
    
    def save_candidate(self, candidate_data: Dict) -> str:
        """
        Save candidate data to a JSON file.
        
        Args:
            candidate_data: Dictionary containing candidate information
            
        Returns:
            Filename where data was saved
        """
        # Add timestamp
        candidate_data['timestamp'] = datetime.now().isoformat()
        candidate_data['interview_id'] = self._generate_interview_id()
        
        # Create filename based on timestamp and name
        name = candidate_data.get('name', 'unknown').replace(' ', '_')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{name}_{timestamp}.json"
        filepath = os.path.join(self.data_dir, filename)
        
        # Save to file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(candidate_data, f, indent=4, ensure_ascii=False)
        
        print(f"✅ Candidate data saved: {filename}")
        return filename
    
    def _generate_interview_id(self) -> str:
        """Generate a unique interview ID"""
        return f"TS_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    def load_candidate(self, filename: str) -> Optional[Dict]:
        """
        Load candidate data from a JSON file.
        
        Args:
            filename: Name of the file to load
            
        Returns:
            Dictionary containing candidate data or None if file doesn't exist
        """
        filepath = os.path.join(self.data_dir, filename)
        
        if not os.path.exists(filepath):
            print(f"❌ File not found: {filename}")
            return None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        return data
    
    def list_all_candidates(self) -> List[str]:
        """
        List all candidate files.
        
        Returns:
            List of candidate filenames
        """
        files = [f for f in os.listdir(self.data_dir) if f.endswith('.json')]
        return sorted(files, reverse=True)  # Most recent first
    
    def export_to_csv(self, output_file: str = "candidates_export.csv"):
        """
        Export all candidate data to a CSV file.
        
        Args:
            output_file: Name of the output CSV file
        """
        all_candidates = []
        
        for filename in self.list_all_candidates():
            candidate = self.load_candidate(filename)
            if candidate:
                # Flatten the data for CSV
                flat_data = {
                    'interview_id': candidate.get('interview_id', ''),
                    'timestamp': candidate.get('timestamp', ''),
                    'name': candidate.get('name', ''),
                    'email': candidate.get('email', ''),
                    'phone': candidate.get('phone', ''),
                    'experience': candidate.get('experience', ''),
                    'position': candidate.get('position', ''),
                    'location': candidate.get('location', ''),
                    'techstack': candidate.get('techstack', ''),
                    'num_questions': len(candidate.get('questions', [])),
                    'num_answers': len(candidate.get('answers', []))
                }
                all_candidates.append(flat_data)
        
        if all_candidates:
            df = pd.DataFrame(all_candidates)
            output_path = os.path.join(self.data_dir, output_file)
            df.to_csv(output_path, index=False)
            print(f"✅ Exported {len(all_candidates)} candidates to {output_file}")
        else:
            print("❌ No candidates to export")
    
    def get_candidate_summary(self) -> Dict:
        """
        Get a summary of all candidates.
        
        Returns:
            Dictionary with summary statistics
        """
        candidates = self.list_all_candidates()
        
        return {
            'total_candidates': len(candidates),
            'latest_interview': candidates[0] if candidates else None,
            'data_directory': self.data_dir
        }
    
    def anonymize_candidate_data(self, candidate_data: Dict) -> Dict:
        """
        Create an anonymized version of candidate data for sharing.
        
        Args:
            candidate_data: Original candidate data
            
        Returns:
            Anonymized candidate data
        """
        anonymized = candidate_data.copy()
        
        # Remove or mask sensitive information
        if 'email' in anonymized:
            email_parts = anonymized['email'].split('@')
            anonymized['email'] = f"{email_parts[0][:2]}***@{email_parts[1]}"
        
        if 'phone' in anonymized:
            phone = anonymized['phone']
            anonymized['phone'] = f"***-***-{phone[-4:]}" if len(phone) >= 4 else "***-***"
        
        if 'name' in anonymized:
            name_parts = anonymized['name'].split()
            anonymized['name'] = f"{name_parts[0]} {name_parts[-1][0]}." if len(name_parts) > 1 else name_parts[0]
        
        return anonymized