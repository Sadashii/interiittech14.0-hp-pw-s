## Appoach Explanation
## 1 - Text extraction from images
- I have implemented easyocr so we can get all the relevant text from the uploaded aadhar and pan card images
- We can also extend the documents supported to pdf by additional implementation of pypdf to parse pdf files

## 2 - Verificication of aadhar.png being an aadhar card
This step also helps ensure the extracted document is of good-enough quality to accurately extract thed data to use

We look for certain features in the extracted text that are present in all aadhar cards to verify it
- 2 occurances of "Government of India"
- 1 occurance of "Unique Identification Authority of India"
- 1 occurnace of "Your aadhar no"
- 1 occurance of "aadhar is proof...." 

While insignificant, these immediately discard documents that are not aadhar cards, or incomplete photos, or photos with low quality

### 3 - Extraction of important details
As all aadhar cards follow a certain format, we can extract relevant information from results of previous step

- Aadhar number is present directly after the text "your aadhar number", so by selecting the next 25 characters (extra just in case), and performing a regex for the pattern "dddd dddd dddd" - we can extract the aadhar number
- Similarly, we also know aadhar number is present towards the very end of our extracted text, performing another regex search there, we get the aadhar number once again, we match them both to double check
- Similarly, other details are extracted from placeholder locations

### 4, 5 - Verificiation and extraction from pan card
As PAN cards also follow a strict layout, by testing for certain details we can eliminate all images that are not pan cards or of low quality, and by regex search on locations we know the person details will exist, we can extract them as well

### 6 - Cross verificiation
1. We double check the dob to be equal in both documents, otherwise they are rejected
2. The name is also double checked with an allowance for l distance to compensate for ocr errors

### 7 - Data processing
The data input streams and output streams are taken via pathway api, working with files, with some furthur additions, we can change the code to allow continous uploads and processing, so as soon as files are uploaded, they will be verified and results will be added to the file automatically



### To run locally
1. Clone this project locally
2. Move the sample aadhar and pan images to app/sample_docs
3. You can now enter the combinations to test in app/uploads.csv
3. Build docker container with docker build -t pw-s .
4. Run docker container with docker run -it --rm -v "$(pwd)/app:/app/app" pw-s
5. Once finished, app/results.csv will have the results for the processed combinations