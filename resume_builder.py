# enhanced_resume_builder.py
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import ttk
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph, Frame
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from PIL import Image, ImageOps
import tempfile
import os
import textwrap

# ------------------------------
# Paragraph styles (ReportLab)
# ------------------------------
resume_style = ParagraphStyle(
    name="ResumeText",
    fontName="Helvetica",
    fontSize=10,
    leading=13,
    alignment=TA_LEFT,
)

title_style = ParagraphStyle(
    name="SectionTitle",
    fontName="Helvetica-Bold",
    fontSize=12,
    leading=14,
    alignment=TA_LEFT,
)

header_style = ParagraphStyle(
    name="Header",
    fontName="Helvetica-Bold",
    fontSize=28,
    leading=32,
    alignment=TA_CENTER,
    textColor=colors.white,
)

# ------------------------------
# Utility functions
# ------------------------------
def draw_block(c, x, y, width, height, html):
    """
    Draw a paragraph block at x,y with given width and height.
    Returns new y (lower) after drawing.
    """
    frame = Frame(x, y - height, width, height, showBoundary=0)
    story = [Paragraph(html, resume_style)]
    frame.addFromList(story, c)
    return y - (height + 8)

def parse_structured(lines, expected_parts):
    parsed = []
    for line in lines:
        if not line.strip():
            continue
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < expected_parts:
            parts += [""] * (expected_parts - len(parts))
        parsed.append(parts)
    return parsed

def process_profile_image(path, size_px=200, circular=False):
    """
    Open, resize and optionally mask the image into a circular PNG.
    Returns an ImageReader and a temp file path (so ReportLab can use it).
    """
    img = Image.open(path).convert("RGBA")
    img = ImageOps.exif_transpose(img)  # respect orientation
    img = ImageOps.fit(img, (size_px, size_px), Image.LANCZOS)

    if circular:
        # Create circular mask
        mask = Image.new("L", (size_px, size_px), 0)
        from PIL import ImageDraw
        d = ImageDraw.Draw(mask)
        d.ellipse((0, 0, size_px, size_px), fill=255)
        # Apply mask
        img.putalpha(mask)
    else:
        # ensure opaque (no alpha) to avoid odd backgrounds in some templates
        bg = Image.new("RGBA", img.size, (255,255,255,255))
        bg.paste(img, mask=img.split()[3] if img.mode == 'RGBA' else None)
        img = bg

    # Save to temp png
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
    img.save(tmp.name, format="PNG")
    tmp.close()
    return ImageReader(tmp.name), tmp.name

# ------------------------------
# Templates (4 templates) - RESTORED
# ------------------------------
def template_top_left(c, width, height, data, image_reader=None, img_path=None):
    # Blue header
    c.setFillColor(colors.HexColor("#1A3C8E"))
    c.rect(0, height - 120, width, 120, fill=1)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 28)
    c.drawString(40, height - 80, data["name"])

    c.setFont("Helvetica", 10)
    c.drawString(40, height - 100, f"{data['email']}  |  {data['phone']}")

    y = height - 140

    if image_reader:
        # draw profile pic top-right corner of header
        img_w = img_h = 100
        c.drawImage(image_reader, width - img_w - 40, height - img_h - 10, img_w, img_h, mask='auto')

    # Sections
    content_y = y - 20
    contact_html = f"<b>Address:</b> {data['address']}"
    content_y = draw_block(c, 40, content_y, width - 80, 40, contact_html)

    edu_html = "<b>Education</b><br/><br/>"
    for deg, col, yr in data["education"]:
        edu_html += f"<b>{deg}</b><br/>{col} — {yr}<br/><br/>"
    content_y = draw_block(c, 40, content_y, width - 80, 120, edu_html)

    exp_html = "<b>Experience</b><br/><br/>"
    for role, company, dur in data["experience"]:
        exp_html += f"<b>{role}</b><br/>{company} — {dur}<br/><br/>"
    content_y = draw_block(c, 40, content_y, width - 80, 160, exp_html)

    skills_html = "<b>Skills</b><br/><br/>" + "<br/>".join(f"• {s}" for s in data["skills"])
    draw_block(c, 40, content_y, width - 80, 100, skills_html)

def template_sidebar(c, width, height, data, image_reader=None, img_path=None):
    sidebar_w = 160
    c.setFillColor(colors.HexColor("#E8F3FF"))
    c.rect(0, 0, sidebar_w, height, fill=1)

    # If image present, place it in sidebar top
    if image_reader:
        img_w = img_h = 110
        c.drawImage(image_reader, 25, height - img_h - 40, img_w, img_h, mask='auto')

    c.setFont("Helvetica-Bold", 24)
    c.setFillColor(colors.HexColor("#1A3C8E"))
    c.drawString(sidebar_w + 20, height - 60, data["name"])

    c.setFont("Helvetica", 10)
    c.setFillColor(colors.black)
    c.drawString(sidebar_w + 20, height - 80, f"{data['email']}  |  {data['phone']}")

    # Sidebar blocks
    y = height - 170
    skill_html = "<b>Skills</b><br/><br/>" + "<br/>".join(f"• {s}" for s in data["skills"])
    draw_block(c, 20, y, sidebar_w - 40, 180, skill_html)

    lang_html = "<b>Languages</b><br/><br/>" + "<br/>".join(f"• {l}" for l in data["languages"])
    draw_block(c, 20, y - 200, sidebar_w - 40, 120, lang_html)

    # Main column
    x_main = sidebar_w + 20
    y_main = height - 120
    exp_html = "<b>Experience</b><br/><br/>"
    for role, company, dur in data["experience"]:
        exp_html += f"<b>{role}</b><br/>{company} — {dur}<br/><br/>"
    y_main = draw_block(c, x_main, y_main, width - sidebar_w - 40, 220, exp_html)

    edu_html = "<b>Education</b><br/><br/>"
    for deg, col, yr in data["education"]:
        edu_html += f"<b>{deg}</b><br/>{col} — {yr}<br/><br/>"
    draw_block(c, x_main, y_main, width - sidebar_w - 40, 160, edu_html)

def template_top_right(c, width, height, data, image_reader=None, img_path=None):
    # Dark header
    c.setFillColor(colors.HexColor("#333333"))
    c.rect(0, height - 110, width, 110, fill=1)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 30)
    c.drawString(40, height - 70, data["name"])

    if image_reader:
        img_w = img_h = 90
        c.drawImage(image_reader, width - img_w - 40, height - img_h - 10, img_w, img_h, mask='auto')

    c.setFont("Helvetica", 10)
    c.drawString(40, height - 92, f"{data['email']}  |  {data['phone']}")

    y = height - 140
    contact_html = f"<b>Address:</b> {data['address']}"
    y = draw_block(c, 40, y, width - 80, 40, contact_html)

    exp_html = "<b>Experience</b><br/><br/>"
    for r, co, d in data["experience"]:
        exp_html += f"<b>{r}</b><br/>{co} — {d}<br/><br/>"
    y = draw_block(c, 40, y, width - 80, 180, exp_html)

    edu_html = "<b>Education</b><br/><br/>"
    for deg, col, yr in data["education"]:
        edu_html += f"<b>{deg}</b><br/>{col} — {yr}<br/><br/>"
    y = draw_block(c, 40, y, width - 80, 120, edu_html)

    skills_html = "<b>Skills</b><br/><br/>" + "<br/>".join(f"• {s}" for s in data["skills"])
    draw_block(c, 40, y, width - 80, 100, skills_html)

def template_centered_circle(c, width, height, data, image_reader=None, img_path=None):
    # White header with shadowed name
    c.setFillColor(colors.HexColor("#F7F7F7"))
    c.rect(0, height - 140, width, 140, fill=1)

    c.setFont("Helvetica-Bold", 30)
    c.setFillColor(colors.HexColor("#2C3E50"))
    c.drawCentredString(width / 2, height - 60, data["name"])

    # center circular image just below name
    if image_reader:
        img_w = img_h = 140
        c.drawImage(image_reader, (width - img_w) / 2, height - 210, img_w, img_h, mask='auto')

    c.setFont("Helvetica", 10)
    c.drawCentredString(width / 2, height - 225, f"{data['email']}  |  {data['phone']}")

    y = height - 260
    edu_html = "<b>Education</b><br/><br/>"
    for deg, col, yr in data["education"]:
        edu_html += f"<b>{deg}</b><br/>{col} — {yr}<br/><br/>"
    y = draw_block(c, 40, y, width - 80, 140, edu_html)

    exp_html = "<b>Experience</b><br/><br/>"
    for r, co, d in data["experience"]:
        exp_html += f"<b>{r}</b><br/>{co} — {d}<br/><br/>"
    y = draw_block(c, 40, y, width - 80, 200, exp_html)

    skills_html = "<b>Skills</b><br/><br/>" + "<br/>".join(f"• {s}" for s in data["skills"])
    draw_block(c, 40, y, width - 80, 100, skills_html)

# Template mapping
templates = {
    "Top-left Photo (Classic)": template_top_left,
    "Sidebar Photo (Modern)": template_sidebar,
    "Top-right Photo (Modern Dark)": template_top_right,
    "Centered Circular Photo (Premium)": template_centered_circle,
}

# ------------------------------
# PDF generator
# ------------------------------
def generate_resume_pdf(data, template_name, filename, profile_img_path=None, circular_img=False):
    c = canvas.Canvas(filename, pagesize=A4)
    width, height = A4

    image_reader = None
    tmp_img_path = None
    try:
        if profile_img_path:
            # size selection depending on template
            if template_name == "Centered Circular Photo (Premium)":
                size = 300
                circular = True
            elif template_name == "Sidebar Photo (Modern)":
                size = 220
                circular = False
            else:
                size = 180
                circular = False
            image_reader, tmp_img_path = process_profile_image(profile_img_path, size_px=size, circular=circular)
    except Exception as e:
        print("Image processing failed:", e)
        image_reader = None

    # call selected template
    templates[template_name](c, width, height, data, image_reader=image_reader, img_path=tmp_img_path)
    c.showPage()
    c.save()

    # cleanup temp image file
    if tmp_img_path and os.path.exists(tmp_img_path):
        try:
            os.remove(tmp_img_path)
        except:
            pass

# ------------------------------
# Tkinter GUI (Enhanced)
# ------------------------------
class ScrollableFrame(ttk.Frame):
    def __init__(self, container, *args, **kwargs):
        super().__init__(container, *args, **kwargs)
        # Apply a clean, colorful style for the canvas border/background
        canvas = tk.Canvas(self, borderwidth=0, highlightthickness=0, bg="#f5f5f5") 
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        # Make the scrollable frame background a light color
        self.scrollable_frame = ttk.Frame(canvas, style='Input.TFrame') 

        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

def build_gui():
    root = tk.Tk()
    root.title("🎨 Resume Builder")
    root.geometry("800x820") # Slightly larger window
    
    # --- UI Enhancement Start ---
    # 1. Select a modern ttk theme
    style = ttk.Style(root)
    # The 'clam' theme generally offers better customization than 'default' or 'alt'
    style.theme_use('clam') 
    
    # 2. Define colors and custom styles
    PRIMARY_COLOR = "#0078d4" # Microsoft Blue/Modern Blue
    ACCENT_COLOR = "#e1f5fe"  # Light Blue for background/highlight
    FONT_FAMILY = "Segoe UI" # More modern font, or just "Helvetica" if not available

    # Configure General Styles
    style.configure('TLabel', font=(FONT_FAMILY, 10), foreground='#333333')
    style.configure('TFrame', background='white')
    style.configure('Input.TFrame', background='#ffffff') # Frame for input area

    # Configure Headings/Titles
    style.configure('Title.TLabel', font=(FONT_FAMILY, 14, 'bold'), foreground=PRIMARY_COLOR, background='white')
    style.configure('Instruction.TLabel', font=(FONT_FAMILY, 12, 'bold'), foreground='#444444', background=ACCENT_COLOR)

    # Configure Entry/Text widgets
    style.configure('TEntry', fieldbackground='white', bordercolor='#cccccc', relief='flat')
    style.map('TEntry', fieldbackground=[('focus', '#e3f2fd')]) # Light blue on focus

    # Configure Button Styles (Primary Action)
    style.configure('Primary.TButton', 
                    font=(FONT_FAMILY, 10, 'bold'), 
                    foreground='white', 
                    background=PRIMARY_COLOR, 
                    padding=(10, 5))
    style.map('Primary.TButton', 
              background=[('active', '#005a9e'), ('pressed', PRIMARY_COLOR)],
              foreground=[('active', 'white'), ('pressed', 'white')])

    # Configure Button Styles (Secondary Action)
    style.configure('Secondary.TButton', 
                    font=(FONT_FAMILY, 10), 
                    foreground='#333333', 
                    background='#eeeeee', 
                    padding=(10, 5))
    style.map('Secondary.TButton', 
              background=[('active', '#cccccc'), ('pressed', '#eeeeee')])
              
    # Configure the right sidebar
    style.configure('Sidebar.TFrame', background=ACCENT_COLOR)
    # --- UI Enhancement End ---


    # Apply enhanced style to main frames
    main = ttk.Frame(root, padding=15, style='TFrame')
    main.pack(fill="both", expand=True)

    left = ttk.Frame(main, style='TFrame')
    left.pack(side="left", fill="both", expand=True, padx=(0,15))

    right = ttk.Frame(main, width=300, style='Sidebar.TFrame') # Wider sidebar
    right.pack(side="right", fill="y")
    right.pack_propagate(False) # Prevent the frame from shrinking

    # Scrollable form area
    sf = ScrollableFrame(left)
    sf.pack(fill="both", expand=True)

    frm = sf.scrollable_frame
    
    # Helper function for input blocks
    def create_input_block(parent, label_text, var_name, is_text_area=False, height=1, structured_tip=None):
        ttk.Label(parent, text=label_text, style='Title.TLabel').pack(anchor="w", pady=(10, 2))
        if structured_tip:
            ttk.Label(parent, text=f"({structured_tip})", font=(FONT_FAMILY, 8, 'italic')).pack(anchor="w", pady=(0, 2))
        
        if is_text_area:
            widget = tk.Text(parent, height=height, width=60, relief='flat', font=(FONT_FAMILY, 10))
            widget.config(borderwidth=1, highlightthickness=1, highlightbackground="#cccccc", highlightcolor=PRIMARY_COLOR)
        else:
            widget = ttk.Entry(parent, width=60, style='TEntry')
        
        widget.pack(fill="x", ipady=2)
        return widget

    # --- Input Fields using the new helper ---
    name_entry = create_input_block(frm, "👤 Full Name:", "name")
    email_entry = create_input_block(frm, "📧 Email:", "email")
    phone_entry = create_input_block(frm, "📞 Phone:", "phone")
    address_entry = create_input_block(frm, "🏠 Address:", "address")

    edu_text = create_input_block(frm, "🎓 Education:", "education", is_text_area=True, height=5, 
                                  structured_tip="Degree, College, Year (one per line)")

    exp_text = create_input_block(frm, "💼 Experience:", "experience", is_text_area=True, height=6, 
                                  structured_tip="Role, Company, Duration (one per line)")

    skills_text = create_input_block(frm, "🛠️ Skills:", "skills", is_text_area=True, height=5, 
                                    structured_tip="One skill per line")

    cert_text = create_input_block(frm, "🏅 Certifications:", "certifications", is_text_area=True, height=4, 
                                   structured_tip="Title, Year (one per line)")

    lang_text = create_input_block(frm, "🗣️ Languages:", "languages", is_text_area=True, height=3, 
                                  structured_tip="One language per line")

    pub_text = create_input_block(frm, "📝 Publications:", "publications", is_text_area=True, height=4, 
                                  structured_tip="Title, Event, Year (one per line)")
    
    # Template selection
    ttk.Label(frm, text="📄 Select Template:", style='Title.TLabel').pack(anchor="w", pady=(10, 2))
    template_var = tk.StringVar(value=list(templates.keys())[0])
    template_menu = ttk.OptionMenu(frm, template_var, list(templates.keys())[0], *list(templates.keys()))
    template_menu.pack(anchor="w", fill="x")

    # Profile image upload
    ttk.Label(frm, text="🖼️ Profile Photo:", style='Title.TLabel').pack(anchor="w", pady=(10, 2))
    img_frame = ttk.Frame(frm, style='TFrame')
    img_frame.pack(fill="x", pady=5)
    img_path_var = tk.StringVar(value="")
    img_label = ttk.Label(img_frame, text="No file chosen", width=40, relief='groove', padding=5)
    img_label.pack(side="left", fill="x", expand=True)
    thumb_label = ttk.Label(img_frame, background='white')
    thumb_label.pack(side="left", padx=8)

    def choose_image():
        p = filedialog.askopenfilename(filetypes=[("Image files", "*.png;*.jpg;*.jpeg;*.bmp")])
        if p:
            img_path_var.set(p)
            img_label.config(text=os.path.basename(p))
            # show thumbnail
            try:
                # Use a smaller size for the thumbnail to prevent crashes
                im = Image.open(p)
                im = ImageOps.exif_transpose(im)
                im.thumbnail((48,48)) # Smaller thumbnail
                # PIL Image must be converted to PhotoImage or ImageTk.PhotoImage
                # Note: tk.PhotoImage has limited support (PNG, GIF). For JPG/other, PIL's ImageTk is better, 
                # but we'll stick to basic conversion hoping the image isn't too complex.
                im_tk = tk.PhotoImage(im) 
            except Exception as e:
                print(f"Thumbnail error: {e}")
                im_tk = None
            
            # Update thumbnail label
            if im_tk:
                # Keep reference
                thumb_label.image = im_tk
                thumb_label.config(image=im_tk)
            else:
                thumb_label.config(image='')
                
    choose_btn = ttk.Button(img_frame, text="Browse...", command=choose_image, style='Secondary.TButton')
    choose_btn.pack(side="right")

    # Buttons
    btn_frame = ttk.Frame(frm, style='TFrame')
    btn_frame.pack(fill="x", pady=20)
    
    def on_generate():
        raw_edu = edu_text.get("1.0", tk.END).strip().split("\n")
        raw_exp = exp_text.get("1.0", tk.END).strip().split("\n")
        raw_cert = cert_text.get("1.0", tk.END).strip().split("\n")
        raw_lang = lang_text.get("1.0", tk.END).strip().split("\n")
        raw_pub = pub_text.get("1.0", tk.END).strip().split("\n")

        data = {
            "name": name_entry.get().strip() or "Your Name",
            "email": email_entry.get().strip(),
            "phone": phone_entry.get().strip(),
            "address": address_entry.get().strip(),
            "education": parse_structured(raw_edu, 3),
            "experience": parse_structured(raw_exp, 3),
            "skills": [s.strip() for s in skills_text.get("1.0", tk.END).strip().split("\n") if s.strip()],
            "certifications": parse_structured(raw_cert, 2),
            "languages": [l.strip() for l in raw_lang if l.strip()],
            "pubpres": parse_structured(raw_pub, 3),
        }

        file_path = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files","*.pdf")])
        if not file_path:
            return

        template_name = template_var.get()
        profile_img = img_path_var.get() if img_path_var.get() else None

        try:
            generate_resume_pdf(data, template_name, file_path, profile_img_path=profile_img)
            messagebox.showinfo("Saved", f"Saved resume as:\n{file_path}")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate PDF:\n{e}")

    def on_preview():
        raw_edu = edu_text.get("1.0", tk.END).strip()
        raw_exp = exp_text.get("1.0", tk.END).strip()
        raw_skills = skills_text.get("1.0", tk.END).strip()
        preview_text = f"Name: {name_entry.get().strip()}\nEmail: {email_entry.get().strip()}\nPhone: {phone_entry.get().strip()}\n\nEducation:\n{raw_edu}\n\nExperience:\n{raw_exp}\n\nSkills:\n{raw_skills}"
        pv = tk.Toplevel(root)
        pv.title("Quick Preview")
        # Apply style to preview window
        pv_frame = ttk.Frame(pv, padding=10, style='TFrame')
        pv_frame.pack(fill="both", expand=True)
        txt = tk.Text(pv_frame, wrap="word", width=80, height=30, font=(FONT_FAMILY, 10))
        txt.insert("1.0", preview_text)
        txt.config(state="disabled")
        txt.pack(fill="both", expand=True)

    gen_btn = ttk.Button(btn_frame, text="🚀 Generate & Save PDF", command=on_generate, style='Primary.TButton')
    gen_btn.pack(side="left", padx=(0,15))
    prev_btn = ttk.Button(btn_frame, text="👀 Quick Preview", command=on_preview, style='Secondary.TButton')
    prev_btn.pack(side="left")

    # Right side: small instructions / template thumbnails
    right_inner = ttk.Frame(right, style='Sidebar.TFrame', padding=15)
    right_inner.pack(fill="both", expand=True)
    
    ttk.Label(right_inner, text="📄 Available Templates", style='Instruction.TLabel').pack(pady=(5,10))
    for k in templates.keys():
        # Highlight template names
        ttk.Label(right_inner, text=f"• {k}", wraplength=250, justify="left", font=(FONT_FAMILY, 10, 'bold'), background=ACCENT_COLOR).pack(anchor="w", padx=6, pady=4)

    ttk.Separator(right_inner).pack(fill='x', pady=15)
    
    ttk.Label(right_inner, text="💡 Tips for a Great Resume", style='Instruction.TLabel').pack(pady=(5,8))
    tips = (
        "• Ensure all structured fields (e.g., Education) follow the format: Item 1, Item 2, Item 3.\n"
        "• Use 'Quick Preview' to check text formatting before generating the PDF.\n"
        "• Recommended image size: 200x200 to 500x500 pixels for optimal placement in templates."
    )
    ttk.Label(right_inner, text=tips, wraplength=250, justify="left", background=ACCENT_COLOR).pack(padx=6)


    root.mainloop()

if __name__ == "__main__":
    build_gui()
