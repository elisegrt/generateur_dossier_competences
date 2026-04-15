from flask import Flask, render_template, request
import os
import json
import sys

# Add 'core' to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'core'))
import generateur

app = Flask(__name__)

# --- ROUTE 1: Render the homepage ---
@app.route('/')
def index():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    core_dir = os.path.join(base_dir, 'core')
    
    # Load authors to display them in the dropdown
    authors_dict = generateur.load_authors(core_dir)
    
    # We pass the authors to the template
    return render_template('index.html', authors=authors_dict)

# --- ROUTE 2: Process the form submission ---
@app.route('/generer', methods=['POST'])
def process_generation():
    candidate_trigram = request.form.get('trigram').strip().upper()
    
    # We check if it's an existing author or a new one
    author_selection = request.form.get('author_selection')
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    core_dir = os.path.join(base_dir, 'core')
    
    if author_selection == "new":
        # Récupération des 3 champs du formulaire
        new_first = request.form.get('new_author_first_name')
        new_last = request.form.get('new_author_last_name')
        new_phone = request.form.get('new_author_phone')
        
        # Enregistrement du nouvel auteur et récupération de sa clé (son prénom)
        author_first_name = generateur.add_new_author_web(core_dir, new_first, new_last, new_phone)
    else:
        author_first_name = author_selection

    raw_json_string = request.form.get('json_data')

    project_root = os.path.dirname(base_dir)
    output_root_dir = os.path.join(project_root, 'DC_Candidats')

    template_file_path = os.path.join(core_dir, 'template_DC.docx')

    try:
        parsed_json_data = json.loads(raw_json_string)
        generation_result = generateur.generate_cv_web(
            template_path=template_file_path, 
            json_data=parsed_json_data, 
            core_dir=core_dir, 
            output_root_dir=output_root_dir, 
            candidate_trigram=candidate_trigram, 
            author_first_name=author_first_name
        )
        
        # Load authors again for the template refresh
        authors_dict = generateur.load_authors(core_dir)

        if generation_result['success']:
            msg = f"✅ Succès ! Fichiers générés pour {candidate_trigram} dans le dossie DC_Candidats."
            return render_template('index.html', message=msg, status="success", authors=authors_dict)
        else:
            return render_template('index.html', message=f"❌ {generation_result['error']}", status="danger", authors=authors_dict)
    
    except Exception as error:
        authors_dict = generateur.load_authors(core_dir)
        return render_template('index.html', message=f"❌ Erreur : {error}", status="danger", authors=authors_dict)

if __name__ == '__main__':
    app.run(debug=True)