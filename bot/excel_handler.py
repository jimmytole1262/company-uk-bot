"""
Excel handler - STRICT spreadsheet rules enforcement
"""
import pandas as pd
import os
import shutil
from datetime import datetime
from config import (
    INPUT_FILE, OUTPUT_FILE, BACKUP_FILE, COLUMN_MAPPING,
    COLUMNS_TO_UPDATE, PROTECTED_COLUMNS, PROCESS_IF_ACTIVE,
    PROCESS_IF_MISSING_CONTACTS, SKIP_IF_ALL_FILLED,
    SKIP_OUT_OF_LOCATION, AUTOSAVE_PATH, BLANK_VALUE
)

class ExcelHandler:
    def __init__(self):
        self.input_file = INPUT_FILE
        self.output_file = OUTPUT_FILE
        self.original_columns = None
        self.original_column_order = None
    
    def create_backup(self):
        """Create backup before processing"""
        try:
            os.makedirs(os.path.dirname(BACKUP_FILE), exist_ok=True)
            shutil.copy2(self.input_file, BACKUP_FILE)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            dated_backup = BACKUP_FILE.replace('.xlsx', f'_{timestamp}.xlsx')
            shutil.copy2(self.input_file, dated_backup)
            print(f"✅ Backup created: {dated_backup}")
            return True
        except Exception as e:
            print(f"⚠️ Backup failed: {e}")
            return False
    
    def read_companies(self):
        """
        Read companies from Excel
        STRICT RULES: Preserve exact column order and names
        """
        try:
            if not os.path.exists(self.input_file):
                print(f"❌ Input file not found: {self.input_file}")
                return None, []
            
            # ✅ FIXED: Read Excel with dtype=str to prevent type conflicts
            df = pd.read_excel(self.input_file, dtype=str)
            
            # Save original column order (MUST PRESERVE)
            self.original_columns = list(df.columns)
            self.original_column_order = list(df.columns)
            
            print(f"✅ Loaded {len(df)} rows")
            print(f"📋 Columns: {len(self.original_columns)}")
            
            # Verify required columns exist
            missing_cols = []
            for col in COLUMNS_TO_UPDATE:
                if col not in df.columns:
                    missing_cols.append(col)
            
            if missing_cols:
                print(f"⚠️ Missing columns: {missing_cols}")
                print("❌ Cannot proceed - columns missing from spreadsheet")
                return None, []
            
            # Filter companies to process
            companies_to_process = []
            
            for idx, row in df.iterrows():
                # Get business name
                business_name = str(row.get(COLUMN_MAPPING['business_name'], '')).strip()
                if not business_name or business_name.lower() in ['', 'nan', 'none']:
                    continue
                
                # Check company status
                company_status = str(row.get(COLUMN_MAPPING['company_status'], '')).strip()
                
                # SKIP if out of location
                if SKIP_OUT_OF_LOCATION:
                    if 'out of location' in company_status.lower():
                        continue
                
                # SKIP if not active
                if PROCESS_IF_ACTIVE:
                    if company_status.lower() not in ['active', '']:
                        continue
                
                # Check if ALL contacts already filled
                if SKIP_IF_ALL_FILLED:
                    contact_values = []
                    for col in COLUMNS_TO_UPDATE:
                        val = str(row.get(col, '')).strip()
                        contact_values.append(val not in ['', 'nan', 'None', 'N/A'])
                    
                    if all(contact_values):
                        continue  # All filled, skip
                
                # Check if at least ONE contact is missing
                if PROCESS_IF_MISSING_CONTACTS:
                    has_missing = any([
                        str(row.get(col, '')).strip() in ['', 'nan', 'None', 'N/A']
                        for col in COLUMNS_TO_UPDATE
                    ])
                    
                    if not has_missing:
                        continue  # No missing contacts, skip
                
                # Company qualifies
                companies_to_process.append({
                    'index': idx,
                    'business_name': business_name,
                    'address': str(row.get(COLUMN_MAPPING['address'], '')).strip(),
                    'city': str(row.get(COLUMN_MAPPING['city'], '')).strip(),
                    'zip_code': str(row.get(COLUMN_MAPPING['zip_code'], '')).strip()
                })
            
            print(f"🎯 {len(companies_to_process)} companies need contact info")
            
            return df, companies_to_process
        
        except Exception as e:
            print(f"❌ Error reading Excel: {e}")
            import traceback
            traceback.print_exc()
            return None, []
    
    def update_row(self, df, index, updates):
        """
        Update ONLY allowed columns
        STRICT: Do not touch protected columns
        ✅ FIXED: Handles dtype conversion properly
        """
        for col, value in updates.items():
            # SAFETY CHECK: Only update if column is allowed
            if col not in COLUMNS_TO_UPDATE:
                print(f"⚠️ Attempted to update protected column '{col}' - BLOCKED")
                continue
            
            # Only update if value is valid (not empty/None)
            if value and str(value).strip():
                # ✅ CRITICAL FIX: Convert column to object dtype before inserting strings
                if col in df.columns:
                    if df[col].dtype != 'object':
                        df[col] = df[col].astype('object')
                
                # Check current value
                current_value = str(df.at[index, col]).strip()
                
                # Only update if currently empty OR we're correcting wrong info
                if current_value in ['', 'nan', 'None', 'N/A']:
                    df.at[index, col] = value
                else:
                    # Value exists - only update if new value is better
                    # (For now, preserve existing data)
                    pass
        
        return df
    
    def save_results(self, df):
        """
        Save results - STRICT format preservation
        ❌ NO new columns
        ❌ NO column reordering
        ❌ NO column renaming
        """
        try:
            # CRITICAL: Restore original column order
            if self.original_column_order:
                # Ensure no columns were added
                current_cols = set(df.columns)
                original_cols = set(self.original_column_order)
                
                if current_cols != original_cols:
                    print("⚠️ WARNING: Column mismatch detected!")
                    added = current_cols - original_cols
                    removed = original_cols - current_cols
                    if added:
                        print(f"   Added (will remove): {added}")
                        df = df.drop(columns=list(added))
                    if removed:
                        print(f"   Missing: {removed}")
                
                # Reorder to exact original order
                df = df[self.original_column_order]
            
            # Replace NaN with empty string (not "NaN" text)
            df = df.fillna(BLANK_VALUE)
            
            # Save to Excel
            df.to_excel(self.output_file, index=False)
            print(f"\n✅ Results saved: {self.output_file}")
            
            return True
        
        except Exception as e:
            print(f"❌ Error saving: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def autosave(self, df, count):
        """Create autosave backup"""
        try:
            os.makedirs(AUTOSAVE_PATH, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            autosave_file = os.path.join(AUTOSAVE_PATH, f"autosave_{count}_{timestamp}.xlsx")
            
            # Preserve column order in autosave too
            if self.original_column_order:
                df = df[self.original_column_order]
            
            df = df.fillna(BLANK_VALUE)
            df.to_excel(autosave_file, index=False)
            print(f"\n💾 Autosaved: {autosave_file}")
            return True
        except Exception as e:
            print(f"⚠️ Autosave failed: {e}")
            return False
    
    # ✅ FIXED METHOD: write_results - NOW INCLUDES SOCIAL MEDIA
    def write_results(self, results, output_file):
        """Write scraped results back to Excel"""
        try:
            # ✅ FIXED: Read current Excel with dtype=str
            df = pd.read_excel(self.input_file, dtype=str)
            
            print(f"\n📝 Writing {len(results)} results to Excel...")
            print(f"📋 Excel has {len(df)} rows")
            print(f"📋 Looking in column: {COLUMN_MAPPING['business_name']}")
            
            # Update rows with results
            updated_count = 0
            for result in results:
                company_name = result.get('company_name')
                print(f"\n🔍 Processing result for: {company_name}")
                
                if not company_name:
                    print(f"   ❌ No company name in result!")
                    continue
                
                # Find matching row
                mask = df[COLUMN_MAPPING['business_name']] == company_name
                print(f"   🔎 Found {mask.sum()} matches in Excel")
                
                if not mask.any():
                    print(f"   ⚠️ Company not found in Excel: {company_name}")
                    continue
                
                idx = df[mask].index[0]
                print(f"   📍 Excel row index: {idx}")
                
                # Prepare updates using COLUMN_MAPPING
                updates = {}
                
                # Email - USE COLUMN_MAPPING
                if result.get('api_email') or result.get('web_emails'):
                    email = result.get('api_email') or result.get('web_emails', '').split(',')[0].strip()
                    if email and email not in ['', 'None', 'nan']:
                        updates[COLUMN_MAPPING['email']] = email
                        print(f"   📧 Will update email: {email}")
                
                # Phone - USE COLUMN_MAPPING
                if result.get('api_phone') or result.get('web_phones'):
                    phone = result.get('api_phone') or result.get('web_phones', '').split(',')[0].strip()
                    if phone and phone not in ['', 'None', 'nan']:
                        updates[COLUMN_MAPPING['telephone']] = phone
                        print(f"   📞 Will update phone: {phone}")
                
                # Website - USE COLUMN_MAPPING
                if result.get('api_website'):
                    website = result.get('api_website')
                    if website and website not in ['', 'None', 'nan']:
                        updates[COLUMN_MAPPING['website']] = website
                        print(f"   🌐 Will update website: {website}")
                
                # ✅ NEW: Facebook - USE COLUMN_MAPPING
                if result.get('facebook'):
                    facebook = result.get('facebook')
                    if facebook and facebook not in ['', 'None', 'nan']:
                        if 'facebook' in COLUMN_MAPPING:
                            updates[COLUMN_MAPPING['facebook']] = facebook
                            print(f"   📘 Will update Facebook: {facebook}")
                
                # ✅ NEW: LinkedIn - USE COLUMN_MAPPING
                if result.get('linkedin'):
                    linkedin = result.get('linkedin')
                    if linkedin and linkedin not in ['', 'None', 'nan']:
                        if 'linkedin' in COLUMN_MAPPING:
                            updates[COLUMN_MAPPING['linkedin']] = linkedin
                            print(f"   💼 Will update LinkedIn: {linkedin}")
                
                # ✅ NEW: Instagram - USE COLUMN_MAPPING
                if result.get('instagram'):
                    instagram = result.get('instagram')
                    if instagram and instagram not in ['', 'None', 'nan']:
                        if 'instagram' in COLUMN_MAPPING:
                            updates[COLUMN_MAPPING['instagram']] = instagram
                            print(f"   📷 Will update Instagram: {instagram}")
                
                # ✅ NEW: Twitter - USE COLUMN_MAPPING
                if result.get('twitter'):
                    twitter = result.get('twitter')
                    if twitter and twitter not in ['', 'None', 'nan']:
                        if 'twitter' in COLUMN_MAPPING:
                            updates[COLUMN_MAPPING['twitter']] = twitter
                            print(f"   🐦 Will update Twitter: {twitter}")
                
                # Apply updates
                if updates:
                    print(f"   🔧 Applying {len(updates)} updates...")
                    self.update_row(df, idx, updates)
                    updated_count += 1
                    print(f"   ✅ Updated: {company_name}")
                else:
                    print(f"   ⚠️ No valid data to update")
            
            # Save results
            print(f"\n💾 Saving {updated_count} updates to Excel...")
            if self.save_results(df):
                print(f"✅ Successfully updated {updated_count} companies")
                return True
            
            return False
            
        except Exception as e:
            print(f"❌ Failed to write results: {e}")
            import traceback
            traceback.print_exc()
            return False