import os
import sys
import logging
import subprocess
import ctypes
from ctypes import wintypes
import winreg

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Package lists with sizes in MB
targets = ['Clipchamp.Clipchamp', 'Microsoft.549981C3F5F10', 'Microsoft.BingNews',
           'Microsoft.BingSearch', 'Microsoft.BingWeather', 'Microsoft.GamingApp',
           'Microsoft.GetHelp', 'Microsoft.Getstarted', 'Microsoft.MicrosoftOfficeHub',
           'Microsoft.MicrosoftSolitaireCollection', 'Microsoft.People',
           'Microsoft.PowerAutomateDesktop', 'Microsoft.Todos', 'Microsoft.WindowsAlarms',
           'microsoft.windowscommunicationsapps', 'Microsoft.WindowsFeedbackHub',
           'Microsoft.WindowsMaps', 'Microsoft.WindowsSoundRecorder', 'Microsoft.Xbox.TCUI',
           'Microsoft.XboxGamingOverlay', 'Microsoft.XboxGameOverlay',
           'Microsoft.XboxSpeechToTextOverlay', 'Microsoft.YourPhone', 'Microsoft.ZuneMusic',
           'Microsoft.ZuneVideo', 'MicrosoftCorporationII.QuickAssist_', 'MicrosoftTeams',
           'MicrosoftCorporationII.MicrosoftFamily']

orig_mb = [42, 2, 30, 0.4, 0.6, 360, 244, 23, 1, 68, 25, 2, 1.2, 23, 211, 41, 45, 2, 12,
           3, 1, 2, 36, 35, 5, 300, -1]

others = ['Microsoft.Windows.Photos', 'Microsoft.Paint', 'MSTeams', 'Microsoft.ScreenSketch',
          'MicrosoftWindows.Client.WebExperience', 'MicrosoftWindows.CrossDevice',
          'Microsoft.StorePurchaseApp', 'Microsoft.OutlookForWindows', 'Microsoft.SecHealthUI',
          'Microsoft.WindowsCamera', 'Microsoft.WindowsNotepad', 'Microsoft.WindowsCalculator',
          'Microsoft.XboxIdentityProvider', 'Microsoft.MicrosoftStickyNotes',
          'Microsoft.Windows.DevHome']

othr_mb = [523, 417, 300, 212, 167, 92, 47, 45, 24, 22, 20, 17, 11, 2, 2]

keepers = ['Microsoft.WindowsTerminal', 'Microsoft.HEIFImageExtension',
           'Microsoft.VP9VideoExtensions', 'Microsoft.HEVCVideoExtension',
           'Microsoft.AV1VideoExtension', 'Microsoft.AVCEncoderVideoExtension',
           'Microsoft.RawImageExtension', 'Microsoft.ApplicationCompatibilityEnhancements',
           'Microsoft.MPEG2VideoExtension', 'Microsoft.WebMediaExtensions',
           'Microsoft.WebpImageExtension']

keep_mb = [19, 14, 7, 6, 5, 4, 3.3, 3, 3, 2.9, 1.6]

# Registry manipulation helper functions
def set_registry_value(hive, key_path, value_name, value_type, value_data):
    """Safely set a registry value with error handling."""
    try:
        with winreg.OpenKey(hive, key_path, 0, winreg.KEY_SET_VALUE) as key:
            winreg.SetValueEx(key, value_name, 0, value_type, value_data)
        return True
    except FileNotFoundError:
        try:
            # Create the key if it doesn't exist
            with winreg.CreateKey(hive, key_path) as key:
                winreg.SetValueEx(key, value_name, 0, value_type, value_data)
            return True
        except Exception as e:
            logging.error(f"Failed to create registry key {key_path}: {e}")
            return False
    except Exception as e:
        logging.error(f"Failed to set registry value {key_path}\\{value_name}: {e}")
        return False

def delete_registry_key(hive, key_path):
    """Safely delete a registry key with error handling."""
    try:
        winreg.DeleteKey(hive, key_path)
        return True
    except FileNotFoundError:
        logging.info(f"Registry key {key_path} not found (already deleted)")
        return True
    except Exception as e:
        logging.error(f"Failed to delete registry key {key_path}: {e}")
        return False

def run_command(cmd):
    """Run a command with error handling."""
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode != 0:
            logging.error(f"Command failed: {cmd}\nError: {result.stderr}")
        return result.returncode == 0
    except Exception as e:
        logging.error(f"Failed to run command {cmd}: {e}")
        return False

# Main debloating functions
def remove_onedrive(mount_path):
    """Remove OneDrive setup file."""
    onedrive_path = os.path.join(mount_path, "Windows", "System32", "OneDriveSetup.exe")
    try:
        if os.path.exists(onedrive_path):
            os.remove(onedrive_path)
            logging.info(f"Removed OneDrive setup: {onedrive_path}")
        else:
            logging.info("OneDrive setup file not found")
    except Exception as e:
        logging.error(f"Failed to remove OneDrive setup: {e}")

def disable_sponsored_apps():
    """Disable sponsored apps and content delivery."""
    logging.info("Disabling sponsored apps and content delivery")
    
    registry_changes = [
        # Content delivery manager settings
        ("HKLM\\zNTUSER\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "OemPreInstalledAppsEnabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "PreInstalledAppsEnabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SilentInstalledAppsEnabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "ContentDeliveryAllowed", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "FeatureManagementEnabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "PreInstalledAppsEverEnabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SoftLandingEnabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SubscribedContentEnabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SystemPaneSuggestionsEnabled", winreg.REG_DWORD, 0),
        
        # Specific content subscriptions
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SubscribedContent-310093Enabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SubscribedContent-338388Enabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SubscribedContent-338389Enabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SubscribedContent-338393Enabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SubscribedContent-353694Enabled", winreg.REG_DWORD, 0),
        ("HKLM\\zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager", 
         "SubscribedContent-353696Enabled", winreg.REG_DWORD, 0),
        
        # Cloud content and consumer features
        ("HKLM\\zSOFTWARE\\Policies\\Microsoft\\Windows\\CloudContent", 
         "DisableWindowsConsumerFeatures", winreg.REG_DWORD, 1),
        ("HKLM\\zSOFTWARE\\Policies\\Microsoft\\Windows\\CloudContent", 
         "DisableConsumerAccountStateContent", winreg.REG_DWORD, 1),
        ("HKLM\\zSOFTWARE\\Policies\\Microsoft\\Windows\\CloudContent", 
         "DisableCloudOptimizedContent", winreg.REG_DWORD, 1),
        
        # Push to install and other policies
        ("HKLM\\zSOFTWARE\\Policies\\Microsoft\\PushToInstall", 
         "DisablePushToInstall", winreg.REG_DWORD, 1),
        ("HKLM\\zSOFTWARE\\Policies\\Microsoft\\MRT", 
         "DontOfferThroughWUAU", winreg.REG_DWORD, 1),
        
        # Start menu configuration
        ("HKLM\\zSOFTWARE\\Microsoft\\PolicyManager\\current\\device\\Start", 
         "ConfigureStartPins", winreg.REG_SZ, '{"pinnedList": [{}]}'),
    ]
    
    for key_path, value_name, value_type, value_data in registry_changes:
        hive = winreg.HKEY_LOCAL_MACHINE if key_path.startswith("HKLM") else winreg.HKEY_CURRENT_USER
        clean_path = key_path.replace("HKLM\\", "").replace("HKCU\\", "")
        set_registry_value(hive, clean_path, value_name, value_type, value_data)
    
    # Delete subscription and suggested apps keys
    try:
        delete_registry_key(winreg.HKEY_LOCAL_MACHINE, 
                           "zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager\\Subscriptions")
        delete_registry_key(winreg.HKEY_LOCAL_MACHINE, 
                           "zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager\\SuggestedApps")
    except Exception as e:
        logging.error(f"Failed to delete subscription keys: {e}")

def disable_chat():
    """Disable Windows Chat icon and Teams integration."""
    logging.info("Disabling Chat icon and Teams integration")
    
    set_registry_value(winreg.HKEY_LOCAL_MACHINE, 
                      "zSOFTWARE\\Policies\\Microsoft\\Windows\\Windows Chat",
                      "ChatIcon", winreg.REG_DWORD, 3)
    
    set_registry_value(winreg.HKEY_LOCAL_MACHINE,
                      "zNTUSER\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced",
                      "TaskbarMn", winreg.REG_DWORD, 0)

def delete_edge_registry():
    """Remove Edge-related registry entries."""
    logging.info("Removing Edge related registries")
    
    edge_keys = [
        "zSOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Microsoft Edge",
        "zSOFTWARE\\WOW6432Node\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Microsoft Edge Update"
    ]
    
    for key in edge_keys:
        delete_registry_key(winreg.HKEY_LOCAL_MACHINE, key)

def disable_onedrive_registry():
    """Disable OneDrive folder backup via registry."""
    logging.info("Disabling OneDrive folder backup")
    
    set_registry_value(winreg.HKEY_LOCAL_MACHINE,
                      "zSOFTWARE\\Policies\\Microsoft\\Windows\\OneDrive",
                      "DisableFileSyncNGSC", winreg.REG_DWORD, 1)

def disable_devhome_outlook():
    """Prevent installation of DevHome and Outlook."""
    logging.info("Preventing installation of DevHome and Outlook")
    
    # Mark updates as completed
    set_registry_value(winreg.HKEY_LOCAL_MACHINE,
                      "zSOFTWARE\\Microsoft\\Windows\\CurrentVersion\\WindowsUpdate\\Orchestrator\\UScheduler\\OutlookUpdate",
                      "workCompleted", winreg.REG_DWORD, 1)
    
    set_registry_value(winreg.HKEY_LOCAL_MACHINE,
                      "zSOFTWARE\\Microsoft\\Windows\\CurrentVersion\\WindowsUpdate\\Orchestrator\\UScheduler\\DevHomeUpdate",
                      "workCompleted", winreg.REG_DWORD, 1)
    
    # Delete OOBE update entries
    delete_registry_key(winreg.HKEY_LOCAL_MACHINE,
                       "zSOFTWARE\\Microsoft\\WindowsUpdate\\Orchestrator\\UScheduler_Oobe\\OutlookUpdate")
    delete_registry_key(winreg.HKEY_LOCAL_MACHINE,
                       "zSOFTWARE\\Microsoft\\WindowsUpdate\\Orchestrator\\UScheduler_Oobe\\DevHomeUpdate")

def delete_miscellaneous_tasks():
    """Delete various telemetry and tracking scheduled tasks."""
    logging.info('Deleting telemetry and tracking scheduled tasks')
    
    task_guids = [
        "{0600DD45-FAF2-4131-A006-0B17509B9F78}",  # Application Compatibility Appraiser
        "{4738DE7A-BCC1-4E2D-B1B0-CADB044BFA81}",  # Customer Experience Improvement Program
        "{6FAC31FA-4A85-4E64-BFD5-2154FF4594B3}",  # Customer Experience Improvement Program
        "{FC931F16-B50A-472E-B061-B6F79A71EF59}",  # Customer Experience Improvement Program
        "{0671EB05-7D95-4153-A32B-1426B9FE61DB}",  # Program Data Updater
        "{87BF85F4-2CE1-4160-96EA-52F554AA28A2}",  # autochk proxy
        "{8A9C643C-3D74-4099-B6BD-9C6D170898B1}",  # autochk proxy
        "{E3176A65-4E44-4ED3-AA73-3283660ACB9C}",  # QueueReporting
    ]
    
    for guid in task_guids:
        key_path = f"zSOFTWARE\\Microsoft\\Windows NT\\CurrentVersion\\Schedule\\TaskCache\\Tasks\\{guid}"
        delete_registry_key(winreg.HKEY_LOCAL_MACHINE, key_path)
    
    logging.info("Task cleanup complete!")

def disable_reserved_storage():
    """Disable Windows reserved storage."""
    logging.info("Disabling reserved storage")
    
    set_registry_value(winreg.HKEY_LOCAL_MACHINE,
                      "zSOFTWARE\\Microsoft\\Windows\\CurrentVersion\\ReserveManager",
                      "ShippedWithReserves", winreg.REG_DWORD, 0)

def enable_oobe_bypass():
    """Enable OOBE (Out of Box Experience) bypass."""
    logging.info("Enabling OOBE bypass")
    
    set_registry_value(winreg.HKEY_LOCAL_MACHINE,
                      "zSOFTWARE\\Microsoft\\Windows\\CurrentVersion\\OOBE",
                      "BypassNRO", winreg.REG_DWORD, 1)

def disable_bitlocker():
    """Disable BitLocker Device Encryption."""
    logging.info("Disabling BitLocker Device Encryption")
    
    set_registry_value(winreg.HKEY_LOCAL_MACHINE,
                      "zSYSTEM\\ControlSet001\\Control\\BitLocker",
                      "PreventDeviceEncryption", winreg.REG_DWORD, 1)

def disable_user_telemetry():
    """Disable user-specific telemetry and data collection."""
    logging.info("Disabling User Telemetry")
    
    telemetry_settings = [
        ("zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\AdvertisingInfo", 
         "Enabled", winreg.REG_DWORD, 0),
        ("zNTUSER\\Software\\Microsoft\\Windows\\CurrentVersion\\Privacy", 
         "TailoredExperiencesWithDiagnosticDataEnabled", winreg.REG_DWORD, 0),
        ("zNTUSER\\Software\\Microsoft\\Speech_OneCore\\Settings\\OnlineSpeechPrivacy", 
         "HasAccepted", winreg.REG_DWORD, 0),
        ("zNTUSER\\Software\\Microsoft\\Input\\TIPC", 
         "Enabled", winreg.REG_DWORD, 0),
        ("zNTUSER\\Software\\Microsoft\\InputPersonalization", 
         "RestrictImplicitInkCollection", winreg.REG_DWORD, 1),
        ("zNTUSER\\Software\\Microsoft\\InputPersonalization", 
         "RestrictImplicitTextCollection", winreg.REG_DWORD, 1),
        ("zNTUSER\\Software\\Microsoft\\InputPersonalization\\TrainedDataStore", 
         "HarvestContacts", winreg.REG_DWORD, 0),
        ("zNTUSER\\Software\\Microsoft\\Personalization\\Settings", 
         "AcceptedPrivacyPolicy", winreg.REG_DWORD, 0),
        ("zSOFTWARE\\Policies\\Microsoft\\Windows\\DataCollection", 
         "AllowTelemetry", winreg.REG_DWORD, 0),
    ]
    
    for key_path, value_name, value_type, value_data in telemetry_settings:
        set_registry_value(winreg.HKEY_LOCAL_MACHINE, key_path, value_name, value_type, value_data)

def disable_system_telemetry():
    """Disable system-level telemetry services."""
    logging.info("Disabling System Telemetry")
    
    # Disable dmwappushservice (Data Management Warehouse Application Push service)
    set_registry_value(winreg.HKEY_LOCAL_MACHINE,
                      "zSYSTEM\\ControlSet001\\Services\\dmwappushservice",
                      "Start", winreg.REG_DWORD, 4)  # 4 = Disabled

def bypass_requirements():
    """Bypass Windows 11 hardware requirements."""
    logging.info("Bypassing system requirements")
    
    # Bypass unsupported hardware notifications
    unsupported_hw_settings = [
        ("zDEFAULT\\Control Panel\\UnsupportedHardwareNotificationCache", "SV1", winreg.REG_DWORD, 0),
        ("zDEFAULT\\Control Panel\\UnsupportedHardwareNotificationCache", "SV2", winreg.REG_DWORD, 0),
        ("zNTUSER\\Control Panel\\UnsupportedHardwareNotificationCache", "SV1", winreg.REG_DWORD, 0),
        ("zNTUSER\\Control Panel\\UnsupportedHardwareNotificationCache", "SV2", winreg.REG_DWORD, 0),
    ]
    
    # Setup lab config bypasses
    lab_config_settings = [
        ("zSYSTEM\\Setup\\LabConfig", "BypassCPUCheck", winreg.REG_DWORD, 1),
        ("zSYSTEM\\Setup\\LabConfig", "BypassRAMCheck", winreg.REG_DWORD, 1),
        ("zSYSTEM\\Setup\\LabConfig", "BypassSecureBootCheck", winreg.REG_DWORD, 1),
        ("zSYSTEM\\Setup\\LabConfig", "BypassStorageCheck", winreg.REG_DWORD, 1),
        ("zSYSTEM\\Setup\\LabConfig", "BypassTPMCheck", winreg.REG_DWORD, 1),
        ("zSYSTEM\\Setup\\MoSetup", "AllowUpgradesWithUnsupportedTPMOrCPU", winreg.REG_DWORD, 1),
    ]
    
    all_settings = unsupported_hw_settings + lab_config_settings
    
    for key_path, value_name, value_type, value_data in all_settings:
        set_registry_value(winreg.HKEY_LOCAL_MACHINE, key_path, value_name, value_type, value_data)
    
    logging.info("Hardware requirement bypass complete!")

def is_admin():
    """Check if script is running with administrator privileges."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

def remove_packages(package_list, package_type="target"):
    """Remove Windows packages using PowerShell."""
    logging.info(f"Removing {package_type} packages")
    
    for package in package_list:
        cmd = f'powershell -Command "Get-AppxPackage -Name \'{package}\' | Remove-AppxPackage"'
        if run_command(cmd):
            logging.info(f"Successfully removed package: {package}")
        else:
            logging.warning(f"Failed to remove package: {package}")

def main():
    """Main function to run all debloating operations."""
    if not is_admin():
        logging.error("This script requires administrator privileges!")
        sys.exit(1)
    
    logging.info("Starting Windows debloating process...")
    
    # Get mount path from command line or use default
    mount_path = sys.argv[1] if len(sys.argv) > 1 else "C:\\"
    
    try:
        # Run all debloating functions
        remove_onedrive(mount_path)
        disable_sponsored_apps()
        disable_chat()
        delete_edge_registry()
        disable_onedrive_registry()
        disable_devhome_outlook()
        delete_miscellaneous_tasks()
        disable_reserved_storage()
        enable_oobe_bypass()
        disable_bitlocker()
        disable_user_telemetry()
        disable_system_telemetry()
        bypass_requirements()
        
        # Remove bloatware packages
        remove_packages(targets, "target")
        
        logging.info("Windows debloating process completed successfully!")
        
        # Print summary
        total_target_size = sum(size for size in orig_mb if size > 0)
        total_others_size = sum(othr_mb)
        logging.info(f"Approximate space saved from target packages: {total_target_size} MB")
        logging.info(f"Additional space available from optional packages: {total_others_size} MB")
        
    except Exception as e:
        logging.error(f"An error occurred during the debloating process: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()