import easyocr
import string
from fuzzysearch import find_near_matches
import re
import pathway as pw

class UploadedDocuments(pw.Schema):
    _id: int
    aadhar_file: str
    pan_file: str
    
    valid: bool
    message: str
    name: str
    dob: str
    aadhar_number: str
    pan_number: str
    father_name: str


reader = easyocr.Reader(['en', 'hi'])

def readdocument(doc_name):
    # can also support pdf documents parsing with pypdf and a simple if condition on filetype
    content = reader.readtext(
        f"./app/sample_docs/{doc_name}", 
        paragraph=True,
        detail=0,
        )
    
    content = ["".join(c for c in para if c in string.printable) for para in content]

    return "\n".join(content)

def verify_and_extract_aadhar(content):
    # Match a few common details in aadhar card to ensure it is an aadhar card
    goi_matches = find_near_matches("Government of India", content, max_l_dist=4)
    if len(goi_matches) != 2: return [False, {}]

    uidai_match = find_near_matches("Unique Identification Authority of India", content, max_l_dist=5)
    if len(uidai_match) != 1: return [False, {}]

    your_aadhar_number_match = find_near_matches("Your Aadhar No", content, max_l_dist=5)
    if len(your_aadhar_number_match) != 1: return [False, {}]

    pointless_string_match = find_near_matches("Aadhaar is proof of identity, not of citizenship or date of birth. It should be used with verification (online authentication, or scanning of QR code / offline XML).", content, max_l_dist=10)
    if len(pointless_string_match) != 1: return [False, {}]


    details = {}

    # Extract the name after second "Government of India"
    second_goi = goi_matches[1]
    name_substr = content[second_goi.end:]
    name_mp = re.search(r"^[^/]+", name_substr)
    if name_mp == None: return [False, {}]
    details['name'] = name_mp.group(0).strip().upper()
    
    # Extract the dob from following characters
    dob_substr = name_substr[len(name_mp.group(0)):]
    dob_mp = re.search(r"\d{2}[/|]{1,2}\d{2}[/|]{1,2}\d{4}", dob_substr)
    if dob_mp == None: return [False, {}]
    details['dob'] = dob_mp.group(0).strip().replace("|", "/").replace("//", "/")

    
    # Extract the two occurances of aadhar number
    first_substr = content[your_aadhar_number_match[0].end:your_aadhar_number_match[0].end+25]
    first_occur = re.search(r"\d{4}\s\d{4}\s\d{4}", first_substr).group(0).strip()
    second_occur = re.search(r"\d{4}\s\d{4}\s\d{4}", dob_substr).group(0).strip()
    if first_occur != second_occur: return [False, {}]
    details['aadhar_number'] = first_occur


    return [True, details]

def verify_and_extract_pan(content):
    head_match = find_near_matches("INCOME TAX DEPARTMENT GOVT OF INDIA", content, max_l_dist=6)
    if len(head_match) != 1 or head_match[0].start != 0: return [False, {}]


    content = content[head_match[0].end:].strip()
    panc_title_match = find_near_matches("Permanent Account Number Card", content, max_l_dist=4)
    if len(panc_title_match) != 1 or panc_title_match[0].start != 0: return [False, {}]


    details = {}

    content = content[panc_title_match[0].end:].strip().upper()
    pan_match = re.match(r"([A-Z]{5})([0-9OIlSB]{4})([A-Z])", content)
    if pan_match == None: return [False, {}]
    part1, part2, part3 = pan_match.groups()
    part2 = part2.replace('O','0').replace('I','1').replace('L','1').replace('S','5').replace('B','8')
    part3 = part3.replace('0','O')
    pan_number = part1.upper() + part2 + part3
    details['pan_number'] = pan_number

    content = content[10:].strip()

    word_name_match = find_near_matches("NAME", content, max_l_dist=1)
    if len(word_name_match) == 2:
        content = content[word_name_match[0].end:]

    # now the content is [name] fathers name [name 2] date of birth [dob]

    fathers_name_match = find_near_matches("FATHER S NAME", content, max_l_dist=5)
    if len(fathers_name_match) != 1: return [False, {}]
    dob_match = find_near_matches("DATE OF BIRTH", content, max_l_dist=4)
    if len(dob_match) != 1: return [False, {}]

    details['name'] = content[0:fathers_name_match[0].start].strip()
    details['father_name'] = content[fathers_name_match[0].end:dob_match[0].start].strip()



    dob_mp = re.search(r"\d{2}[/|]{1,2}\d{2}[/|]{1,2}\d{4}", content[dob_match[0].end:])
    if dob_mp == None: return [False, {}]
    details['dob'] = dob_mp.group(0).strip().replace("|", "/").replace("//", "/")

    return [True, details]

def crossreference(aadhar, pan):
    if (aadhar['dob'] != pan['dob']): return False

    name_match = find_near_matches(aadhar['name'], pan['name'], max_l_dist=int(1 + len(aadhar['name']) / 5))
    if len(name_match) != 1: return False

    return True

@pw.udf
def verify_documents(row):
    aadhar_content = readdocument(row['aadhar_file']).strip()
    aadhar_details = verify_and_extract_aadhar(aadhar_content)

    pan_content = readdocument(row['pan_file']).strip()
    pan_details = verify_and_extract_pan(pan_content)

    message = None

    if (aadhar_details[0] == False):
        message = "Aadhar card likely fraud or illegible."
    elif (pan_details[0] == False):
        message = "PAN Card likely frad or illegible."
    else:
        same = crossreference(aadhar_details[1], pan_details[1])

        if (same):
            message = "Valid."
            print("Aadhar and pan belong to same person.")

            return {
                    "_id": row['_id'], 
                    "aadhar_file": row['aadhar_file'],
                    "pan_file": row['pan_file'],
                    "valid": True, 
                    "message": "Valid",
                    "name": aadhar_details[1]['name'], 
                    "dob": aadhar_details[1]['dob'], 
                    "aadhar_number": aadhar_details[1]['aadhar_number'], 
                    "pan_number": pan_details[1]['pan_number'], 
                    "father_name": pan_details[1]['father_name']
                }
        else:
            message = "Unable to match aadhar and pan to same person"

    return {
        "_id": row["_id"], 
        "aadhar_file": row["aadhar_file"],
        "pan_file": row["pan_file"],
        "valid": False, 
        "message": message,
        "name": None,
        "dob": None,
        "aadhar_number": None,
        "pan_number": None,
        "father_name": None
    }


if __name__ == "__main__":
    uploaded = pw.io.csv.read("./app/uploads.csv", schema=UploadedDocuments, mode="static")

    # just read the file, sample

    pw.run()