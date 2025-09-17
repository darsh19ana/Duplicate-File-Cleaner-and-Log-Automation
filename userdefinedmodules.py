import os
import sys
import hashlib
from datetime import datetime
import smtplib
import ssl
from email.message import EmailMessage
from config import SENDER_EMAIL, SENDER_PASSWORD

"""
This function calculates the MD5 checksum of a file.

Args:
    path (str): Path to the file.
    blocksize (int, optional): Size of chunks to read at a time. Defaults to 1024.

Returns:
    str: MD5 checksum (hexadecimal string).
"""
def calculatechecksum(path, blocksize = 1024):
    fobj = open(path, "rb")
    hobj = hashlib.md5()

    # Read the file in chunks and update hash
    buffer = fobj.read(blocksize)
    while len(buffer)>0:
        hobj.update(buffer)
        buffer = fobj.read(blocksize)
    fobj.close()

    return hobj.hexdigest()

"""
This function traverses a directory and prints the checksum of each file.

Args:
    directoryname (str): Path to the directory.
"""
def directorywatcher(directoryname):
    flag = os.path.isabs(directoryname)

    # Convert to absolute path if not already
    if(flag == False):
        directoryname = os.path.abspath(directoryname)

    # Validate directory existence
    flag = os.path.exists(directoryname)
    if(flag==False):
        print("the path is invalid")
        exit()

    flag = os.path.isdir(directoryname)
    if flag == False:
        print("the path is valid but the traget is not a directory")
        exit()

    # Walk through directory and print checksums
    for foldername, subfoldername, filenames in os.walk(directoryname):
        for fname in filenames:
            fname = os.path.join(foldername, fname)
            checksum = calculatechecksum(fname)
            print("filename: ", fname)
            print("checksum: ", checksum)
            print()

        # Create a placeholder log file
        filename = "Marvellous\log.txt"
        fobj = open(filename, "w")

"""
Find duplicate files in a directory by comparing checksums.

Args:
    directoryname (str): Path to the directory.

Returns:
    tuple: (dictionary of checksum -> file list, total number of files scanned)
"""
def findduplicate(directoryname):
    flag = os.path.isabs(directoryname)

    if(flag == False):
        directoryname = os.path.abspath(directoryname)

    flag = os.path.exists(directoryname)
    if(flag==False):
        print("the path is invalid")
        exit()

    flag = os.path.isdir(directoryname)
    if flag == False:
        print("the path is valid but the traget is not a directory")
        exit()

    duplicate = {}

    total_files = 0

    # Walk through the directory and group files by checksum
    for foldername, subfoldername, filenames in os.walk(directoryname):
        for fname in filenames:
            total_files += 1
            fname = os.path.join(foldername, fname)
            checksum = calculatechecksum(fname)

            if checksum in duplicate:
                duplicate[checksum].append(fname)
            else:
                duplicate[checksum] = [fname]

    return duplicate, total_files

"""
Delete duplicate files, keeping only the first occurrence.

Args:
    duplicates_dict (dict): Dictionary mapping checksum -> list of file paths.

Returns:
    list: List of deleted file paths.
"""
def delete_duplicates(duplicates_dict):
    # Extract groups with more than one file
    duplicates = list(filter(lambda x: len(x) > 1, duplicates_dict.values()))
    deleted_files = []

    # Delete all but the first file in each group
    for group in duplicates:
        for file in group[1:]:  # Keep the first file, delete rest
            try:
                os.remove(file)
                deleted_files.append(file)
            except Exception as e:
                print(f"Failed to delete {file}: {e}")
    
    return deleted_files

"""
Create a log file containing the list of deleted duplicates.

Args:
    duplicates (list): List of deleted file paths.

Returns:
    str: Path to the generated log file.
"""
def create_log(duplicates):
    # Ensure log directory exists
    if not os.path.exists("Marvellous"):
        os.makedirs("Marvellous")

    log_name = f"log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    log_path = os.path.join("Marvellous", log_name)

    # Write deleted files into the log
    fobj = open(log_path, 'w')
    fobj.write("Duplicate Files Removed:\n")
    for file in duplicates:
        fobj.write(file + "\n")

    return log_path

"""
Send an email report with the duplicate file removal summary.

Args:
    to_email (str): Recipient email address.
    log_file_path (str): Path to the log file.
    start_time (datetime): Operation start time.
    total_scanned (int): Total number of files scanned.
    total_duplicates (int): Number of duplicates deleted.
"""
def send_mail(to_email, log_file_path, start_time, total_scanned, total_duplicates):
    sender_email = SENDER_EMAIL
    sender_password = SENDER_PASSWORD

    # Create email message
    msg = EmailMessage()
    msg['Subject'] = 'Duplicate File Removal Report'
    msg['From'] = sender_email
    msg['To'] = to_email

    # Email body
    body = f"""
    Duplicate File Removal Operation Summary:

    Starting Time: {start_time}
    Total Files Scanned: {total_scanned}
    Duplicate Files Deleted: {total_duplicates}

    Please find attached the detailed log.
    """
    msg.set_content(body)

    # Attach the log file
    fobj = open(log_file_path, "rb")
    msg.add_attachment(fobj.read(), maintype="application", subtype="octet-stream", filename=os.path.basename(log_file_path))

    # Send email via Gmail SMTP server
    context = ssl.create_default_context()
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
        server.login(sender_email, sender_password)
        server.send_message(msg)