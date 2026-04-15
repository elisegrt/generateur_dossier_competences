from docxtpl import DocxTemplate
import json
import os
from docx2pdf import convert

# Terminal formatting codes
class Style:
    BOLD = '\033[1m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    END = '\033[0m'

def load_authors(base_dir):
    """Loads the authors list from the external JSON file. Creates it if it doesn't exist."""
    authors_file = os.path.join(base_dir, "authors.json")
    
    if os.path.exists(authors_file):
        with open(authors_file, 'r', encoding='utf-8') as file_obj:
            return json.load(file_obj)
    else:
        # Default list for the very first execution
        default_authors = {
            "franck": {"name": "Franck KABRI", "phone": "06 82 65 10 28"},
            "alexis": {"name": "Alexis BOUCHER", "phone": "06 81 68 52 87"},
            "mael": {"name": "Maël ZOUGA", "phone": "07 86 28 92 61"},
            "maël": {"name": "Maël ZOUGA", "phone": "07 86 28 92 61"}
        }
        save_authors(base_dir, default_authors)
        return default_authors

def save_authors(base_dir, authors_dict):
    """Saves the authors dictionary to the external JSON file."""
    authors_file = os.path.join(base_dir, "authors.json")
    with open(authors_file, 'w', encoding='utf-8') as file_obj:
        json.dump(authors_dict, file_obj, indent=4, ensure_ascii=False)

def format_phone_number(phone_number):
    """Formats a phone number with spaces every two digits."""
    clean_phone = phone_number.replace(" ", "").replace(".", "").replace("-", "")
    return " ".join(clean_phone[i:i+2] for i in range(0, len(clean_phone), 2))

def add_new_author_web(base_dir, first_name, last_name, raw_phone):
    """Formats and saves a new author to the JSON file, returns the author key."""
    authors_dict = load_authors(base_dir)
    
    formatted_phone = format_phone_number(raw_phone)
    full_name = f"{first_name.strip().capitalize()} {last_name.strip().upper()}"
    
    first_name_key = first_name.strip().lower()
    
    # Save the new author
    authors_dict[first_name_key] = {
        "name": full_name,
        "phone": formatted_phone
    }
    
    save_authors(base_dir, authors_dict)
    return first_name_key

def get_author_info_web(base_dir, first_name_input, candidate_trigram):
    """Silently retrieves author info for the web version. No terminal inputs."""
    authors_dict = load_authors(base_dir)
    
    if first_name_input in authors_dict:
        author_data = authors_dict[first_name_input]
    else:
        author_data = {
            "name": first_name_input.capitalize(), 
            "phone": "Non fourni (ajoutez-le dans authors.json)"
        }
    
    return {
        "trigram": candidate_trigram, 
        "author_name": author_data["name"], 
        "author_phone": author_data["phone"]
    }

def clean_context(data_dict):
    """Recursively traverses the dictionary/list to escape XML special characters."""
    if isinstance(data_dict, dict):
        return {key: clean_context(value) for key, value in data_dict.items()}
    elif isinstance(data_dict, list):
        return [clean_context(item) for item in data_dict]
    elif isinstance(data_dict, str):
        return data_dict.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    return data_dict

def fix_json_dates(template_context):
    """Applies the business rule: if start_date == end_date, end_date is cleared."""
    sections_to_check = ['educations', 'certifications', 'experiences', 'projects']
    
    for section in sections_to_check:
        if section in template_context:
            for item in template_context[section]:
                if item.get('start_date') == item.get('end_date'):
                    item['end_date'] = ""
    return template_context

def generate_cv_web(template_path, json_data, core_dir, output_root_dir, candidate_trigram, author_first_name):
    """Main function called by Flask. Receives JSON data directly in memory."""
    try:
        word_doc = DocxTemplate(template_path)
    except Exception as error:
        return {"success": False, "error": f"Impossible de charger le template Word : {error}"}

    # Preparation des donnees en memoire (plus besoin de lire de fichier)
    try:
        template_context = fix_json_dates(json_data)
    except Exception as error:
         return {"success": False, "error": f"Erreur lors de la préparation des données JSON : {error}"}

    user_inputs = get_author_info_web(core_dir, author_first_name, candidate_trigram)
    template_context['author'] = user_inputs['author_name']
    template_context['phone'] = user_inputs['author_phone']
    
    if 'profil' not in template_context: 
        template_context['profil'] = {}
    template_context['profil']['trigram'] = user_inputs['trigram']
    
    template_context = clean_context(template_context)

    try:
        word_doc.render(template_context)
    except Exception as error:
        return {"success": False, "error": f"Erreur pendant la fusion des balises : {error}"}

    # Setup specific output folder for the candidate
    candidate_folder = os.path.join(output_root_dir, candidate_trigram)
    os.makedirs(candidate_folder, exist_ok=True)

    output_docx_path = os.path.join(candidate_folder, f"Dossier_competences_{candidate_trigram}.docx")
    output_pdf_path = os.path.join(candidate_folder, f"Dossier_competences_{candidate_trigram}.pdf")

    try:
        word_doc.save(output_docx_path)
    except PermissionError:
        return {"success": False, "error": "Le fichier Word final est ouvert sur votre ordinateur. Fermez-le et réessayez."}
    except Exception as error:
        return {"success": False, "error": f"Sauvegarde Word impossible : {error}"}

    try:
        convert(output_docx_path, output_pdf_path)
        return {"success": True}
    except Exception as error:
        return {"success": True, "warning": f"Word généré, mais la conversion PDF a échoué ({error})"}