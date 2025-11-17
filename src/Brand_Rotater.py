import json
import os

class Brand_Rotater:
    def __init__(self, Brand_Per_Cycle, Json_path='data/brands.json', Index=0):
        self.BPC = Brand_Per_Cycle
        
        # # Get the directory where THIS script is located (src/)
        # script_dir = os.path.dirname(os.path.abspath(__file__))
        
        # # Go up one level to project root, then into data/
        # project_root = os.path.dirname(script_dir)
        # json_path = os.path.join(project_root, 'data', Json_file)
        
        # print(f"📂 Looking for: {json_path}")
        
        # if not os.path.exists(json_path):
        #     raise FileNotFoundError(f"❌ Cannot find {Json_file} at {json_path}")
        
        with open(Json_path, 'r', encoding='utf-8') as file:
            self.brands_data = json.load(file)
        
        self.brand_list = list(self.brands_data.keys())
        self.total_brands = len(self.brand_list)
        self.index = Index
        
        print(f"✅ Loaded {self.total_brands} brands")

    def Get_Brand_Batch(self):
        """Get next batch of brands"""
        batch = []
        
        for i in range(self.BPC):
            brand_name = self.brand_list[self.index]
            brand_info = self.brands_data[brand_name].copy()
            brand_info['name'] = brand_name
            batch.append(brand_info)
            
            self.index = (self.index + 1) % self.total_brands
        
        return batch
    
    def Get_Brand_Names(self):
        """Get just the names of the next batch"""
        batch = []
        temp_index = self.index
        
        for i in range(self.BPC):
            batch.append(self.brand_list[temp_index])
            temp_index = (temp_index + 1) % self.total_brands
        
        return batch
    
    def Reset_Index(self):
        """Reset rotation to beginning"""
        self.index = 0
    
    def Get_All_Brands(self):
        """Get all brand data"""
        return self.brands_data
    
    def Get_Brand_Info(self, brand_name):
        """Get info for specific brand"""
        return self.brands_data.get(brand_name, None)


if __name__ == "__main__":
    # Initialize rotater
    Brand_Per_Cycle = 2
    rotater = Brand_Rotater(
        Brand_Per_Cycle,
    )
    
    print("\n" + "="*60)
    print("ROTATION DEMO")
    print("="*60)
    
    # Simulate 3 cycles
    for cycle in range(1, 4):
        print(f"\n🔄 Cycle {cycle}:")
        
        batch = rotater.Get_Brand_Batch()
        
        
        # Initialize empty lists for each 
        print(batch)
