import re
import os
import sys
import argparse
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def convert_pfs_format(input_path: str, output_path: str) -> None:
    """
    Convert newer .pfs format (v3.5.0) to older format (v3.1.0).
    
    New format: FeatureName\t{Selector=Value}\tFeatureValue
    Old format: Selector\tValue
                FeatureName\tFeatureValue
    
    Args:
        input_path: Path to the source .pfs file.
        output_path: Path where the converted file will be saved.
    """
    
    if not os.path.exists(input_path):
        logging.error(f"Input file not found: {input_path}")
        sys.exit(1)

    try:
        # Read the file
        with open(input_path, 'r', encoding='utf-8', errors='ignore') as f:
            lines = f.readlines()
        
        converted_lines = []
        conversion_count = 0
        
        # Pattern to match new format: FeatureName\t{Selector=Value}\tFeatureValue
        # Captures: Group 1 (Name), Group 2 (Inside Brackets), Group 3 (Value)
        pattern = re.compile(r'^(\w+)\t\{([^}]+)\}\t(.+)$')
        
        for line in lines:
            match = pattern.match(line)
            
            if match:
                conversion_count += 1
                feature_name = match.group(1)
                selectors_str = match.group(2)
                feature_value = match.group(3)
                
                # Parse selectors (can be multiple separated by tabs or spaces)
                # Example: "ROIZoneSelector=Zone0"
                selector_pairs = re.findall(r'(\w+)=(\w+)', selectors_str)
                
                # Add selector lines first (Old Format: Selector\tValue)
                for selector_name, selector_value in selector_pairs:
                    converted_lines.append(f"{selector_name}\t{selector_value}\n")
                
                # Then add the feature line (Old Format: FeatureName\tFeatureValue)
                converted_lines.append(f"{feature_name}\t{feature_value}\n")
            else:
                # Keep line as-is
                converted_lines.append(line)
        
        # Write to output file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.writelines(converted_lines)
            
        if conversion_count > 0:
            logging.info(f"Successfully converted {conversion_count} lines.")
            logging.info(f"Output saved to: {output_path}")
        else:
            logging.info("No lines required conversion. File copied as-is.")
            logging.info(f"Output saved to: {output_path}")

    except Exception as e:
        logging.error(f"An error occurred during conversion: {e}")
        sys.exit(1)

def main():
    # Initialize argument parser
    parser = argparse.ArgumentParser(
        description="Convert PFS files from v3.5.0 format to v3.1.0 format."
    )
    
    # Add arguments
    parser.add_argument(
        "-i", "--input", 
        required=True, 
        help="Path to the input .pfs file"
    )
    parser.add_argument(
        "-o", "--output", 
        required=True, 
        help="Path to save the converted output .pfs file"
    )
    
    # Parse arguments
    args = parser.parse_args()
    
    # Run conversion
    convert_pfs_format(args.input, args.output)

if __name__ == "__main__":
    main()