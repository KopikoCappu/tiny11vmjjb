import importlib
import logging

import registry 
from preprocess_entries import preprocess_entries
from delete_keys import delete_keys
from update_keys import update_keys
from utils import get_identifier, delete_paths, copy_paths

# Constants for registry key paths
_PKG_KEYS_APPX = r"SOFTWARE\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages"
_PKG_KEYS_HKCU = r"Software\Classes\Local Settings\Software\Microsoft\Windows\CurrentVersion\AppModel\Repository\Packages"
_PKG_KEYS_HKLM = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Appx\AppxAllUserStore\Applications"


def apply_changeset(changes, image, system_path):
    """Apply a changeset to a Windows image."""
    try:
        sys_apps = registry.get_provisioned(system_path)  # TODO: move this into metadata? Always one list.
    except Exception as e:
        logging.error(f"Failed to get provisioned apps: {e}")
        sys_apps = []

    # First, copy any critical files, then delete as necessary.
    if (path_pairs_to_copy := changes.get("copy_path")):
        try:
            copy_paths(system_path, path_pairs_to_copy)
            logging.info(f"Copied {len(path_pairs_to_copy)} path pairs")
        except Exception as e:
            logging.error(f"Failed to copy paths: {e}")

    if (paths_to_delete := changes.get("delete_path")):
        try:
            delete_paths(system_path, paths_to_delete)
            logging.info(f"Deleted {len(paths_to_delete)} paths")
        except Exception as e:
            logging.error(f"Failed to delete paths: {e}")

    # Handle registry changes (AppX packages, key entry addition / update / removal)
    if "registry" in changes:
        bloat_keys = []
        
        # Make a list of keys to remove to get rid of (unprovision) the "bloatware"
        if (bloat := changes["registry"].get("unprovision")):
            targets = [pkg for pkg in sys_apps if "_" in pkg and pkg.split("_")[0] in bloat]
            bloat_keys = [_PKG_KEYS_APPX + "\\" + bloater for bloater in targets]
            bloat_keys += [_PKG_KEYS_HKCU + "\\" + bloater for bloater in targets]
            bloat_keys += [_PKG_KEYS_HKLM + "\\" + bloater for bloater in targets]
            logging.info(f"Found {len(targets)} bloatware packages to remove")

        # Grab a list of keys to be removed; add the bloatware keys to that list.
        to_be_deleted = []
        if (registry_deletes := changes["registry"].get("delete")):
            to_be_deleted = list(registry_deletes)  # Create a copy
        
        # Add bloatware keys to deletion list
        if bloat_keys:
            to_be_deleted.extend(bloat_keys)
        
        # Get the list of updates / additions to make.
        to_update = changes["registry"].get("update", [])

        # Only proceed if there are registry changes to make
        if to_be_deleted or to_update:
            try:
                # Prepare the keys to be changed; opens hives and expands paths, etc.
                target_sets = {"update": to_update, "delete": to_be_deleted}
                hives, action_set = preprocess_entries(system_path, target_sets)

                # Output: { ("HIVENAME": OPENED_HIVE or None)* },
                #         { ("ACTIONTYPE": { ("HIVENAME": [KEY_PATH*]) })* }
                
                # Process deletions
                if "delete" in action_set:
                    for hive_name, key_paths in action_set["delete"].items():
                        if hive_name in hives and hives[hive_name] is not None:
                            try:
                                delete_keys(hives[hive_name], key_paths)
                                logging.info(f"Deleted {len(key_paths)} keys from {hive_name}")
                            except Exception as e:
                                logging.error(f"Failed to delete keys from {hive_name}: {e}")

                # Process updates
                if "update" in action_set:
                    for hive_name, key_data in action_set["update"].items():
                        if hive_name in hives and hives[hive_name] is not None:
                            try:
                                update_keys(hives[hive_name], key_data)
                                logging.info(f"Updated keys in {hive_name}")
                            except Exception as e:
                                logging.error(f"Failed to update keys in {hive_name}: {e}")

                # Unload / save hives once finished with keys
                for hive_name, hive in hives.items():
                    if hive is not None:
                        try:
                            hive.close()  # or save() depending on your registry module
                            logging.debug(f"Closed hive: {hive_name}")
                        except Exception as e:
                            logging.error(f"Failed to close hive {hive_name}: {e}")

            except Exception as e:
                logging.error(f"Failed to process registry changes: {e}")

    # Handle callable special functions
    if (last_call := changes.get("callable")):  # Fixed variable name from 'instructions'
        if len(last_call):
            try:
                last_call = last_call.decode() if isinstance(last_call, bytes) else last_call
                call_pair = ["", last_call] if isinstance(last_call, str) else last_call

                if len(call_pair) == 2:
                    execute_special_function(*call_pair)
                else:
                    logging.warning(f"Callable ({last_call}) should be a string or pair. Ignoring.")
            except Exception as e:
                logging.error(f"Failed to process callable: {e}")
        else:
            logging.warning("Empty callable special function entry; ignoring.")

    # TODO: what about "dependents"?...
    logging.info("Changeset application completed")


def execute_special_function(call_module, call_name):
    """Execute a special function from a module or global scope."""
    functor = None
    
    if not call_name:
        logging.warning("No call for special function; this should never happen! Ignoring.")
        return

    if call_module:
        try:
            imported_module = importlib.import_module(call_module)
            if hasattr(imported_module, call_name):
                functor = getattr(imported_module, call_name)
                if not callable(functor):
                    logging.warning(f"Attribute {call_name} in {call_module} is not callable")
                    functor = None
            else:
                logging.warning(f"Module {call_module} does not have attribute {call_name}")
        except ImportError as e:
            logging.error(f"Error loading '{call_module}' module; ignoring. [{e}]")
        except Exception as e:
            logging.error(f"Unexpected error loading module {call_module}: {e}")

    # If module loading failed or no module specified, try to get from global scope
    if not functor:
        try:
            functor = get_identifier(call_name)
        except Exception as e:
            logging.error(f"Failed to get identifier {call_name}: {e}")

    # If no valid callable object was found, warn and return.
    if not functor:
        logging.warning(f"Module and call [{call_module}, {call_name}] invalid. Ignoring.")
        return

    # Verify it's callable before executing
    if not callable(functor):
        logging.warning(f"Object {call_name} is not callable. Ignoring.")
        return

    # Finally, call the successfully identified special function, then return.
    try:
        result = functor()
        logging.info(f"Successfully executed special function: {call_module}.{call_name}")
        return result
    except Exception as e:
        logging.error(f"Error executing special function {call_module}.{call_name}: {e}")


def validate_changeset(changes):
    """Validate the structure of a changeset before applying it."""
    if not isinstance(changes, dict):
        raise ValueError("Changeset must be a dictionary")
    
    valid_keys = {"copy_path", "delete_path", "registry", "callable", "dependents"}
    unknown_keys = set(changes.keys()) - valid_keys
    if unknown_keys:
        logging.warning(f"Unknown changeset keys: {unknown_keys}")
    
    # Validate registry section
    if "registry" in changes:
        registry_changes = changes["registry"]
        if not isinstance(registry_changes, dict):
            raise ValueError("Registry section must be a dictionary")
        
        valid_registry_keys = {"unprovision", "delete", "update"}
        unknown_registry_keys = set(registry_changes.keys()) - valid_registry_keys
        if unknown_registry_keys:
            logging.warning(f"Unknown registry keys: {unknown_registry_keys}")
    
    return True


# Enhanced main function with validation
def apply_changeset_safe(changes, image, system_path):
    """Apply changeset with validation and enhanced error handling."""
    try:
        validate_changeset(changes)
        apply_changeset(changes, image, system_path)
    except Exception as e:
        logging.error(f"Failed to apply changeset: {e}")
        raise