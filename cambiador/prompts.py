from .constantes import *

from pathlib import Path
from tkinter import filedialog, messagebox, colorchooser
from PIL import Image, ImageOps

"""Generación de instrucciones y descripciones para la edición de imágenes."""

class PromptMixin:
    @staticmethod
    def _clean_prompt_text(prompt):
        """Quita párrafos idénticos repetidos y espacios sobrantes sin reescribir reglas."""
        normalized = str(prompt or "").replace("\r\n", "\n").strip()
        paragraphs = []
        seen = set()
        for block in normalized.split("\n\n"):
            block = "\n".join(line.rstrip() for line in block.splitlines()).strip()
            if not block:
                continue
            key = " ".join(block.split()).casefold()
            if key in seen:
                continue
            seen.add(key)
            paragraphs.append(block)
        return "\n\n".join(paragraphs)

    @staticmethod
    def _join_bits(pairs):
        """Une «etiqueta: valor» para los selectores que no están en Automático."""
        return "; ".join(f"{label}: {value.lower()}" for label, value in pairs if value and value != AUTO)

    @staticmethod
    def secondary_inspiration_line_en():
        """Permite inspiración secundaria de otras referencias, nunca de la BASE."""
        return (
            "SECONDARY INSPIRATION: when a visual category has no dedicated reference and no explicit "
            "app setting or written instruction, use suitable visible cues from the other attached non-BASE reference images "
            "as secondary inspiration for that missing category. Do not use the BASE as a style source. "
            "Never copy a reference person's identity, and never override a category that has its own "
            "dedicated reference, explicit user-selected setting or written instruction."
        )

    @staticmethod
    def secondary_inspiration_line_es():
        """Permite inspiración secundaria de otras referencias, nunca de la BASE."""
        return (
            "INSPIRACIÓN SECUNDARIA: cuando una categoría visual no tenga referencia propia ni un ajuste "
            "explícito en la aplicación ni una indicación escrita, utiliza como inspiración secundaria los rasgos adecuados que "
            "puedan observarse en las demás referencias adjuntas, nunca en la foto BASE. No copies la "
            "identidad de ninguna persona de referencia ni alteres una categoría que sí tenga referencia "
            "propia o una opción seleccionada expresamente."
        )

    @staticmethod
    def image_tool_line():
        """Ordena editar las imágenes adjuntas, no redactar otro prompt."""
        return ("ORDEN DIRECTA: REALIZA AHORA LA EDICIÓN DE TODAS LAS FOTOGRAFÍAS ADJUNTAS EN UNA SOLA GENERACIÓN Y DEVUELVE UNA ÚNICA IMAGEN FINAL. "
                "La fotografía BASE y TODAS las referencias disponibles deben analizarse y aplicarse conjuntamente en esta misma petición. "
                "Cada referencia tiene prioridad en la categoría asignada. Si otra categoría no tiene referencia propia ni instrucción, puede inspirarse secundariamente en las demás referencias no BASE, sin copiar identidades ni alterar la categoría asignada. "
                "No dividas el trabajo en parte 1 y parte 2, no generes resultados intermedios y no solicites una segunda generación. "
                "No me redactes otro prompt ni me expliques cómo hacerlo. Usa la herramienta de edición/generación de imágenes disponible en esta conversación. "
                "La primera fotografía adjunta es la BASE y los demás archivos son referencias por categoría. Si no puedes ver las fotografías "
                "adjuntas, dilo claramente y pide que se adjunten; nunca finjas haberlas recibido ni sustituyas la edición por una propuesta de redactar un prompt.")

    def output_format_line(self):
        """Pide el formato de entrega. JPEG siempre comprime algo: calidad 100 % es lo más cercano a «sin comprimir»."""
        if self.output_format_var.get().startswith("PNG"):
            return ("FORMATO DE ENTREGA: entrega el resultado como archivo PNG (.png) sin pérdida de calidad, "
                    "sin marcas de agua y sin reducir la resolución. Si el sistema no permite elegir el formato, "
                    "ofrece el archivo en la mayor calidad disponible.")
        return ("FORMATO DE ENTREGA: entrega el resultado como archivo JPEG (.jpg) con la calidad máxima posible "
                "(calidad 100 %), sin compresión adicional, sin submuestreo de croma (4:4:4), sin marcas de agua "
                "y sin reducir la resolución. Si el sistema no permite elegir el formato, ofrece el archivo en "
                "la mayor calidad disponible.")

    @staticmethod
    def makeup_reference_instruction_en(category):
        instructions = {
            "Facial completo": "Reproduce the complete visible makeup as one coherent design: complexion/base, concealer, contour, bronzer, highlighter, blush, eyeshadow colors and combinations, gradients, eyeliner, mascara, cosmetic lashes, brows, lips, artistic makeup, drawings, face paint, decorative gems, stickers, pearls, glitter and crystals. Match the actual colors, shapes, strokes, textures, finishes, intensity and placement. This full-face reference is exclusive and must not be combined with partial makeup references.",
            "Rostro": "Use this image ONLY for skin/complexion cosmetics: foundation, coverage, concealer, contour, bronzer, highlighter, blush, their colors, placement, blending, intensity, texture and finish. Do not take eye makeup, eyebrow styling or lip makeup from this image.",
            "Ojos": "Use this image ONLY for eye-area cosmetics: eyeshadow colors, combinations and gradients, eyeliner and strokes, mascara, cosmetic lash appearance, cosmetic brow definition, textures and finishes. Do not change eye anatomy, eye shape, size, spacing, position, eyelids or natural iris color.",
            "Labios": "Use this image ONLY for lip cosmetics: lipstick color, lip liner, gloss, matte/satin/shiny finish, texture, intensity and color placement. Do not change the BASE person's lip shape, size, contour or volume.",
        }
        return instructions.get(
            category,
            "Use this image only for the cosmetic element named by its selected category. Identify its visible colors, shape, finish, intensity and placement, and apply them only to that corresponding facial area. Do not alter unrelated areas.",
        )

    @staticmethod
    def makeup_reference_instruction_es(category):
        instructions = {
            "Facial completo": "Reproduce el maquillaje integral visible como un único diseño coherente: base y tratamiento de piel, correctores, contorno, bronceador, iluminador, colorete, colores y combinaciones de sombras, degradados, delineado, máscara, pestañas cosméticas, cejas, labios, maquillaje artístico, dibujos, pintura facial y decoraciones como pedrería, adhesivos, perlas, purpurina y cristales. Respeta los colores, formas, trazos, texturas, acabados, intensidad y colocación reales. Esta referencia de rostro completo es exclusiva y no debe combinarse con referencias parciales.",
            "Rostro": "Utiliza esta imagen ÚNICAMENTE para cosméticos de piel y tez: base, cobertura, correctores, contorno, bronceador, iluminador, colorete, sus colores, colocación, difuminado, intensidad, textura y acabado. No extraigas de esta imagen maquillaje de ojos, diseño cosmético de cejas ni maquillaje de labios.",
            "Ojos": "Utiliza esta imagen ÚNICAMENTE para cosméticos de la zona de ojos: colores, combinaciones y degradados de sombras, delineado y trazos, máscara, aspecto cosmético de pestañas, definición cosmética de cejas, texturas y acabados. No cambies la anatomía, forma, tamaño, separación ni posición de los ojos, los párpados o el color natural del iris.",
            "Labios": "Utiliza esta imagen ÚNICAMENTE para cosméticos de labios: color de pintalabios, perfilado, brillo, acabado mate/satinado/brillante, textura, intensidad y distribución del color. No cambies la forma, tamaño, contorno ni volumen de los labios de la persona BASE.",
        }
        return instructions.get(
            category,
            "Utiliza esta imagen únicamente para el elemento cosmético indicado por su categoría. Identifica sus colores, forma, acabado, intensidad y colocación visibles y aplícalos solo en la zona facial correspondiente. No alteres zonas no relacionadas.",
        )

    def hair_description(self):
        return self._join_bits([
            ("flequillo", self.bangs_var.get()),
            ("peinado", self.hairstyle_var.get()),
            ("longitud del cabello", self.hair_length_var.get()),
        ])

    def nail_description(self):
        return self._join_bits([
            ("longitud de las uñas", self.nail_length_var.get()),
            ("forma de las uñas", self.nail_shape_var.get()),
            ("acabado de las uñas", self.nail_finish_var.get()),
        ])

    def clothing_description(self):
        return self._join_bits([
            ("largo de la prenda", self.garment_length_var.get()),
            ("mangas", self.sleeves_var.get()),
        ])

    def expression_reference_key(self):
        """Elige una referencia no base: primero Pose y después cualquier otra foto disponible."""
        if self.slots["pose"].image is not None:
            return "pose"
        for key in ("ropa", "parte_arriba", "parte_abajo", "peinado", "unas_manos", "unas_pies",
                    "fondo", "calzado"):
            if self.slots[key].image is not None:
                return key
        return None

    def selected_expression_imports(self):
        """Devuelve las importaciones faciales activadas, sin incluir nunca la foto BASE."""
        return [
            key for key in (
                "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
                "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
            ) if self.check_vars[key].get()
        ]

    @staticmethod
    def expression_import_lines_en(number, filename, selected):
        descriptions = {
            "importar_sonrisa": "- SMILE EXPRESSION: take ONLY the muscular gesture and overall expression of smiling (how the smile is expressed and the degree of mouth opening). Do NOT copy or change the BASE person's lips, teeth, mouth shape, mouth size or identity.",
            "importar_mirada": "- GAZE: transfer ONLY the direction and focus of the gaze and its expressive quality. Do NOT copy the reference person's eyes, eye shape, iris, color or identity; do not override the separate eye-openness setting.",
            "importar_inclinacion_actitud": "- HEAD TILT AND ATTITUDE: transfer the visible head inclination and general demeanor (relaxed, serious, casual, posed, etc.) only. Do not copy the reference person's identity, anatomy or facial features, and do not replace the separately specified body pose.",
            "importar_cejas": "- EYEBROW EXPRESSION: transfer ONLY the expressive movement/position of the brows (raised, relaxed or slightly furrowed). Do NOT copy their shape, thickness, color, grooming or design.",
            "importar_apertura_ojos": "- EYE OPENNESS: transfer ONLY the degree of eye opening (open, partly closed or closed), without copying eye shape, size, iris or identity. CRITICAL GLASSES RULE: if the BASE photo shows glasses, preserve those exact glasses. Never remove, replace, move or distort them; adapt the eye edit naturally behind the existing lenses.",
            "importar_mejillas": "- CHEEK EXPRESSION: transfer ONLY the expressive cheek movement (for example, cheeks lifting with a smile or relaxing), not cheekbone shape, facial structure, volume or identity.",
        }
        lines = [f"FACIAL EXPRESSION REFERENCE: use image {number} ({filename}) as the source only for the enabled expression details below. The BASE photo is NEVER an expression source. Use the reference only if the relevant face area is clearly visible; otherwise preserve the BASE expression and do not invent details."]
        lines.extend(descriptions[key] for key in selected)
        lines.append("STRICT LIMIT: transfer only the selected expression gestures. Preserve the BASE person's identity, facial structure and all unselected facial features.")
        return lines

    @staticmethod
    def expression_import_lines_es(number, filename, selected):
        descriptions = {
            "importar_sonrisa": "- IMPORTAR SONRISA: toma ÚNICAMENTE el gesto muscular y la expresión general de sonreír (cómo se manifiesta la sonrisa y cuánto se abre la boca). NO copies ni modifiques los labios, los dientes, la forma o el tamaño de la boca de la persona BASE.",
            "importar_mirada": "- IMPORTAR MIRADA: traslada ÚNICAMENTE la dirección y el foco de la mirada y su cualidad expresiva. NO copies los ojos, su forma, iris, color ni identidad de la referencia; tampoco sustituyas el ajuste independiente de apertura de ojos.",
            "importar_inclinacion_actitud": "- IMPORTAR INCLINACIÓN Y ACTITUD: traslada la inclinación visible de la cabeza y la actitud general (relajada, seria, desenfadada, posada, etc.). No copies la identidad, anatomía ni rasgos faciales de la referencia, ni sustituyas la pose corporal indicada por separado.",
            "importar_cejas": "- IMPORTAR EXPRESIÓN DE CEJAS: traslada ÚNICAMENTE el gesto o movimiento expresivo de las cejas (levantadas, relajadas o ligeramente fruncidas). NO copies su forma, grosor, color, depilado ni diseño.",
            "importar_apertura_ojos": "- IMPORTAR APERTURA DE OJOS: traslada ÚNICAMENTE el grado de apertura (abiertos, entrecerrados o cerrados), sin copiar la forma, tamaño, iris ni identidad de los ojos. REGLA OBLIGATORIA SOBRE GAFAS: si la foto BASE lleva gafas, conserva exactamente esas gafas. Nunca las quites, sustituyas, desplaces ni deformes; adapta el cambio de apertura de ojos detrás de los cristales existentes.",
            "importar_mejillas": "- IMPORTAR EXPRESIÓN DE MEJILLAS: traslada ÚNICAMENTE el movimiento expresivo de las mejillas (por ejemplo, elevadas al sonreír o relajadas), no la forma de los pómulos, estructura facial, volumen ni identidad.",
        }
        lines = [f"REFERENCIA PARA EXPRESIONES FACIALES: utiliza la imagen {number} ({filename}) únicamente como fuente de los gestos activados a continuación. La foto BASE NUNCA puede ser fuente de expresiones. Usa la referencia solo si la zona facial correspondiente se ve con claridad; si no, conserva la expresión de la BASE y no inventes detalles."]
        lines.extend(descriptions[key] for key in selected)
        lines.append("LÍMITE ESTRICTO: transfiere únicamente los gestos expresivos seleccionados. Conserva la identidad, estructura facial y todos los rasgos no seleccionados de la persona BASE.")
        return lines

    def pick_custom_color(self, variable, title):
        """Abre el selector nativo de color y guarda el valor hexadecimal elegido."""
        initial = variable.get().strip() or "#b07a55"
        _rgb, hex_color = colorchooser.askcolor(
            color=initial if initial.startswith("#") else None,
            title=title,
            parent=self,
        )
        if hex_color:
            variable.set(hex_color.upper())

    def update_color_controls(self):
        """Muestra los selectores de color solo cuando son necesarios."""
        if self.hair_color_var.get() == "Personalizado":
            self.hair_picker.grid()
        else:
            self.hair_picker.grid_remove()
        if self.hair_color_var.get() == "Fantasía":
            self.hair_fantasy_frame.grid()
        else:
            self.hair_fantasy_frame.grid_remove()
        # «Personalizado» usa una fotografía de referencia para el tono de piel.
        # El selector hexadecimal se reserva para el color del pelo.
        if self.skin_tone_var.get() == "Personalizado":
            self.skin_ref_frame.grid()
        else:
            self.skin_ref_frame.grid_remove()

    def choose_skin_reference(self):
        path = filedialog.askopenfilename(
            title="Elegir fotografía de referencia para el tono de piel",
            filetypes=[("Imágenes", "*.png *.jpg *.jpeg *.webp *.bmp"), ("Todos", "*.*")]
        )
        if not path:
            return
        try:
            img = ImageOps.exif_transpose(Image.open(path))
            img.load()
            self.skin_reference_image = img.convert("RGB")
            self.skin_ref_label.configure(text=Path(path).name[:18])
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo abrir la imagen:\n{e}")

    def update_photo_mode_ui(self):
        """Aplica las restricciones de Chroma, Con ropa, Solo peinado y Solo uñas."""
        mode = self.base_description.lower() if self.base_is_normal else "chroma"
        if mode == "solo peinado":
            allowed_slots = {"base", "peinado"}
            self.active_slot = self.slots.get("peinado")
        elif mode == "solo uñas":
            allowed_slots = {"base", "unas_manos", "unas_pies"}
            self.active_slot = self.slots.get("base")
        else:
            allowed_slots = set(self.slots)

        for key, slot in self.slots.items():
            slot.set_enabled(key in allowed_slots)
        # Los guantes cubren las uñas de las manos: no se permite cargar
        # una referencia de uñas mientras haya una referencia de guantes.
        if any(item.get("kind") == "Guantes" for item in getattr(self, "accessories", [])):
            self.slots["unas_manos"].set_enabled(False)

        full_mode = mode in ("chroma", "con ropa")
        panels = (self.body_frame, self.hair_frame, self.skin_frame,
                  self.details_frame, self.accessories_frame, self.extra_frame)
        for panel in panels:
            panel.grid_remove()
        self.nails_frame.grid_remove()

        if full_mode:
            for panel in panels:
                panel.grid()
            self.nails_frame.grid()
        elif mode == "solo peinado":
            self.hair_frame.grid()
        elif mode == "solo uñas":
            self.nails_frame.grid()

        if hasattr(self, "bare_legs_choice_frame"):
            self.bare_legs_choice_frame.grid_remove()
        self.update_bare_legs_option()

    def adjustment_lines(self):
        """Devuelve en español los ajustes corporales y de aspecto seleccionados."""
        out = []
        sizes = {"Pequeño": "pecho pequeño", "Mediano": "pecho mediano", "Grande": "pecho grande"}
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(f"- PECHO: dar a la persona un {sizes[chest]}, de aspecto natural y proporcionado bajo la ropa.")
        figures = {
            "Cintura más marcada": "una cintura más definida y estrecha",
            "Caderas más anchas": "caderas más anchas y llenas",
            "Reloj de arena": "una silueta de reloj de arena, con cintura definida y caderas más llenas",
        }
        figure = self.figure_var.get()
        if figure in figures:
            out.append(f"- FIGURA: conseguir {figures[figure]}, de forma realista y proporcionada.")
        height = self.height_var.get()
        if height == "Más alto/a":
            out.append("- ALTURA: hacer que la persona parezca algo más alta, alargando de forma sutil y anatómicamente creíble las proporciones generales. No deformar cabeza, manos ni extremidades.")
        elif height == "Más bajo/a":
            out.append("- ALTURA: hacer que la persona parezca algo más baja, ajustando de forma sutil y anatómicamente creíble las proporciones generales. No deformar cabeza, manos ni extremidades.")
        build = self.build_var.get()
        build_text = {
            "Más delgado/a": "una complexión más delgada y estilizada, reduciendo volumen corporal de manera natural",
            "Más corpulento/a": "una complexión más corpulenta y voluminosa, con cambios proporcionados en el conjunto del cuerpo",
            "Más musculoso/a": "una complexión más musculosa y definida, sin exageraciones",
        }
        if build in build_text:
            out.append(f"- COMPLEXIÓN: {build_text[build]}.")
        skin = self.skin_tone_var.get()
        if skin == "Más claro":
            out.append("- TONO DE PIEL: aclara ligeramente el tono de piel de la persona de la foto base, manteniendo matices naturales y uniformes.")
        elif skin == "Más oscuro":
            out.append("- TONO DE PIEL: oscurece ligeramente el tono de piel de la persona de la foto base, manteniendo matices naturales y uniformes.")
        elif skin == "Personalizado" and self.skin_reference_image is not None:
            out.append("- TONO DE PIEL: toma únicamente el tono de piel de la fotografía de referencia adicional, adaptándolo de forma natural a la iluminación de la foto base. No copies ningún otro elemento de esa fotografía")
        elif skin == "Personalizado":
            out.append("- TONO DE PIEL: conserva el tono de piel de la foto base porque no se ha seleccionado una fotografía de referencia adicional.")
        has_body_adjustments = bool(out)
        v = self.check_vars
        if v["sin_vello_facial"].get():
            out.append("- AFEITADO FACIAL COMPLETO: elimina por completo el vello de barba, bigote, perilla, mentón, mejillas, mandíbula y patillas. No basta con retirar el pelo visible: elimina también la sombra gris, azulada u oscura, los puntos de folículos y cualquier textura o tonalidad que sugiera barba recién afeitada. Deja únicamente esas zonas de crecimiento de vello facial limpias, suaves y uniformes, con tono de piel natural y aspecto delicadamente suavizado/feminizado, sin alterar la identidad, la forma ni la estructura del rostro. No suavices ni retoques el resto de la cara.")
        if v["sin_bulto"].get():
            out.append("- SILUETA: dejar lisa y plana la zona de la entrepierna bajo la ropa, sin bulto visible.")
        if v["sin_vello"].get():
            out.append("- VELLO CORPORAL: eliminar el vello visible de brazos, piernas y demás zonas de piel visibles, manteniendo un aspecto natural.")
        if v["piel_suave"].get():
            out.append("- PIEL: conseguir una piel suave y uniforme, pero realista y con textura natural.")
        if v["maquillaje_natural"].get() and not getattr(self, "makeup_references", []):
            out.append("- MAQUILLAJE NATURAL FEMENINO: aplicar maquillaje femenino suave de diario, con acabado ligero y realista, un toque discreto de colorete, ojos y cejas suavemente definidos y labios con un tono natural. Debe aportar una apariencia femenina sin resultar recargado ni ocultar la textura real de la piel.")
        if v["hombros"].get():
            out.append("- HOMBROS: hacer los hombros ligeramente más estrechos y suaves, manteniendo la anatomía natural.")
        return out

    def bare_legs_requested(self):
        """True para Body o traje de baño en Ropa general con la opción activada."""
        return (
            self.clothing_var.get() in ("Body", "Traje de baño")
            and self.slots["ropa"].image is not None
            and bool(self.bare_legs_var.get())
        )


    @staticmethod
    def _accessory_prompt_en(item, number):
        kind = item.get("kind", "")
        filename = item["filename"]
        location = item.get("location", "").strip()
        if kind == "Gafas":
            return (
                f"- GLASSES — EXACT REPLACEMENT: use image {number} ({filename}) as the only and exact glasses reference. "
                "If the BASE person already wears glasses, completely remove the original pair and replace it with this reference; "
                "if the BASE person wears no glasses, add this pair. Do not keep the original glasses, combine them with the reference, "
                "overlay a second pair, duplicate frames or leave remnants. The reference glasses must be the ONLY glasses in the final image. "
                "This specific replacement instruction overrides any general instruction to preserve the BASE glasses. "
                "Preserve the person's identity and fit the glasses naturally."
            )
        if kind == "Reloj":
            wrist = ("the person's own left wrist (the model's left side, not the viewer's)"
                     if location == "Izquierda" else
                     "the person's own right wrist (the model's right side, not the viewer's)")
            return (
                f"- WATCH — SINGLE REPLACEMENT: use image {number} ({filename}) as the only watch reference. "
                f"Place it only on {wrist}, regardless of which wrist has a watch in the BASE. "
                "If the BASE already contains any watch, remove it completely and replace it with this reference watch at the selected wrist. "
                "Do not retain the original watch, add another watch, duplicate it or overlay watches. "
                "The final image must contain exactly this one reference watch and no other watch."
            )
        if kind == "Pulseras":
            placement = {
                "Izquierda": "the person's own left wrist only",
                "Derecha": "the person's own right wrist only",
                "Ambas": "both wrists (left and right)",
            }.get(location, "the wrist position selected for this reference")
            both = " Reproduce this same bracelet on both wrists." if location == "Ambas" else ""
            return (
                f"- BRACELET: use image {number} ({filename}) as the exact design reference for this independent bracelet. "
                f"Place it on {placement}; left and right refer to the model's own sides, not the viewer's. "
                f"Do not move it to another position, merge it with another reference or replace another bracelet.{both}"
            )
        if kind == "Tobilleras":
            placement = {
                "Izquierda": "the person's own left ankle only",
                "Derecha": "the person's own right ankle only",
                "Ambas": "both ankles (left and right)",
            }.get(location, "the ankle position selected for this reference")
            both = " Reproduce this same anklet on both ankles." if location == "Ambas" else ""
            return (
                f"- ANKLET: use image {number} ({filename}) as the exact design reference for this independent anklet. "
                f"Place it on {placement}; left and right refer to the model's own sides, not the viewer's. "
                f"Do not move it to another position, merge it with another reference or replace another anklet.{both}"
            )
        if kind == "Piercing":
            return f"- PIERCING: place the piercing from image {number} ({filename}) only on {location}, respecting the selected side, anatomy and realistic scale."
        if kind == "Complementos de cabeza":
            return f"- HEAD ACCESSORY: reproduce image {number} ({filename}) faithfully and place it naturally on the head. Preserve the BASE person's face, head shape and hairstyle; do not invent or alter hair to expose the accessory."
        if kind == "Complementos de pelo":
            return f"- HAIR ACCESSORY: reproduce image {number} ({filename}) faithfully in the corresponding hair area. Preserve the BASE hairstyle's cut, parting, length, direction and volume; add only the accessory itself."
        if kind == "Bolsos y riñoneras":
            return f"- BAG / WAIST BAG: reproduce image {number} ({filename}) faithfully. Keep the BASE person's original pose, arm and hand positions, body anatomy and clothing unchanged. Adapt only the strap placement and bag position as needed to fit the existing pose naturally; never change the pose to display the bag."
        if kind in ("Calcetines", "Medias"):
            return f"- {kind.upper()}: reproduce image {number} ({filename}) faithfully only where naturally visible. Omit the item if it would be hidden or unnecessary under high boots or a long garment; never alter shoes, clothing, pose or anatomy to reveal it."
        if kind == "Guantes":
            return f"- GLOVES: reproduce image {number} ({filename}) faithfully. Respect whether the reference shows one glove or a pair: do not invent a second glove when only one is shown, and do not omit either glove when a pair is shown. Fit them naturally to the BASE hands without changing hand anatomy or pose."
        return f"- ACCESSORY ({kind}): reproduce the piece shown in image {number} ({filename}) faithfully and wear it correctly. Show it only if its location is naturally visible; if hidden by the pose, clothing or framing, omit it rather than changing the pose, clothing or anatomy."

    @staticmethod
    def _accessory_prompt_es(item, number):
        kind = item.get("kind", "")
        filename = item["filename"]
        location = item.get("location", "").strip()
        if kind == "Gafas":
            return (
                f"ACCESORIO — GAFAS, SUSTITUCIÓN OBLIGATORIA: utiliza la imagen {number} ({filename}) como única referencia exacta de las gafas. "
                "Si la foto BASE ya lleva gafas, retira completamente las originales y sustitúyelas por las de esta referencia; "
                "si no lleva gafas, añádelas. No conserves las originales, no combines ambos diseños, no superpongas otro par, "
                "no dupliques monturas ni dejes restos. Las gafas de referencia deben ser las ÚNICAS gafas del resultado. "
                "Esta instrucción específica tiene prioridad sobre cualquier regla general que indique conservar las gafas de la BASE. "
                "Mantén la identidad de la persona y adapta las gafas de forma natural."
            )
        if kind == "Reloj":
            wrist = "la muñeca izquierda de la persona (su propio lado izquierdo, no el del espectador)" if location == "Izquierda" else "la muñeca derecha de la persona (su propio lado derecho, no el del espectador)"
            return (
                f"ACCESORIO — RELOJ, SUSTITUCIÓN ÚNICA: utiliza la imagen {number} ({filename}) como única referencia del reloj. "
                f"Colócalo exclusivamente en {wrist}, independientemente de en qué muñeca aparezca un reloj en la BASE. "
                "Si la BASE ya lleva cualquier reloj, retíralo por completo y sustitúyelo por el de esta referencia en la muñeca elegida. "
                "No conserves el reloj original, no añadas otro, no lo dupliques ni superpongas relojes. "
                "El resultado debe contener únicamente este reloj de referencia y ningún otro."
            )
        if kind == "Pulseras":
            placement = {
                "Izquierda": "solo en la muñeca izquierda de la persona",
                "Derecha": "solo en la muñeca derecha de la persona",
                "Ambas": "en ambas muñecas, izquierda y derecha",
            }.get(location, "en la posición de muñeca elegida para esta referencia")
            both = " Reproduce esta misma pulsera en las dos muñecas." if location == "Ambas" else ""
            return (
                f"PULSERA: utiliza la imagen {number} ({filename}) como referencia exacta e independiente de esta pulsera. "
                f"Colócala {placement}; izquierda y derecha se refieren a los lados de la propia persona, no a los del espectador. "
                f"No la cambies de posición, no mezcles su diseño con otra referencia ni sustituyas otra pulsera.{both}"
            )
        if kind == "Tobilleras":
            placement = {
                "Izquierda": "solo en el tobillo izquierdo de la persona",
                "Derecha": "solo en el tobillo derecho de la persona",
                "Ambas": "en ambos tobillos, izquierdo y derecho",
            }.get(location, "en la posición de tobillo elegida para esta referencia")
            both = " Reproduce esta misma tobillera en los dos tobillos." if location == "Ambas" else ""
            return (
                f"TOBILLERA: utiliza la imagen {number} ({filename}) como referencia exacta e independiente de esta tobillera. "
                f"Colócala {placement}; izquierda y derecha se refieren a los lados de la propia persona, no a los del espectador. "
                f"No la cambies de posición, no mezcles su diseño con otra referencia ni sustituyas otra tobillera.{both}"
            )
        if kind == "Piercing":
            return f"PIERCING: utiliza la imagen {number} ({filename}) como referencia del piercing y colócalo exclusivamente en {location}, respetando el lado seleccionado, la anatomía y una escala realista."
        if kind == "Complementos de cabeza":
            return f"COMPLEMENTO DE CABEZA: reproduce fielmente la imagen {number} ({filename}) y colócala de forma natural sobre la cabeza. Conserva el rostro, la forma de la cabeza y el peinado de la BASE; no inventes ni alteres el pelo para hacer visible el complemento."
        if kind == "Complementos de pelo":
            return f"COMPLEMENTO DE PELO: reproduce fielmente la imagen {number} ({filename}) en la zona correspondiente del cabello. Conserva intactos el corte, la raya, la longitud, la dirección y el volumen del peinado de la BASE; añade únicamente el complemento."
        if kind == "Bolsos y riñoneras":
            return f"BOLSO / RIÑONERA: reproduce fielmente la imagen {number} ({filename}). Conserva sin cambios la pose original de la BASE, la posición de brazos y manos, la anatomía y la ropa. Adapta únicamente la colocación de la correa y del bolso para ajustarlos naturalmente a la pose existente; nunca cambies la pose para mostrar el bolso."
        if kind in ("Calcetines", "Medias"):
            return f"{kind.upper()}: reproduce fielmente la imagen {number} ({filename}) solo en las zonas que queden visibles de forma natural. Omite la prenda si queda oculta o resulta innecesaria bajo botas altas o una prenda larga; nunca modifiques el calzado, la ropa, la pose ni la anatomía para mostrarla."
        if kind == "Guantes":
            return f"GUANTES: reproduce fielmente la imagen {number} ({filename}). Respeta si la referencia muestra un solo guante o un par: no inventes el segundo si solo aparece uno y no omitas ninguno si aparece el par. Ajústalos naturalmente a las manos de la BASE sin cambiar su anatomía ni su pose."
        return f"ACCESORIO / JOYERÍA ({kind}): utiliza la imagen {number} ({filename}) como referencia de esta pieza. Reprodúcela fielmente y colócala correctamente, sin sustituirla ni añadir piezas no solicitadas. Muéstrala solo si su ubicación queda visible de forma natural; si la pose, la ropa o el encuadre la ocultan, omítela en lugar de modificar la pose, la ropa o la anatomía."

    def build_prompt(self):
        """Devuelve el mensaje según el estilo elegido (breve o detallado)."""
        self._save_tattoo_location()
        if self.prompt_style_var.get().startswith("Breve"):
            prompt, order = self.build_prompt_brief()
        else:
            prompt, order = self.build_prompt_detailed()
        return self._clean_prompt_text(prompt), order



    def build_prompts_two_phase(self, full_order=None):
        """Divide las referencias en dos partes consecutivas, respetando el orden real del prompt."""
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            raise ValueError("El modo de edición exclusiva de uñas conserva su flujo de una sola fase.")

        if full_order is None:
            _full_prompt, full_order = self.build_prompt()
        total = len(full_order)
        if total <= 8:
            raise ValueError(
                "Hay 9 imágenes o menos contando la foto BASE; debe utilizarse el flujo normal."
            )
        if total > 16:
            raise ValueError(
                f"Hay {total + 1} imágenes contando la foto BASE. Dos partes admiten como máximo "
                "9 imágenes por paso (1 BASE + 8 referencias); elimina al menos "
                f"{total - 16} referencias."
            )

        accessory_kinds = {
            "Complementos de cabeza", "Complementos de pelo", "Gafas", "Pendientes",
            "Piercing", "Collares", "Pulseras", "Reloj", "Anillos",
            "Bolsos y riñoneras", "Guantes", "Calcetines", "Medias", "Tobilleras",
        }

        def reference_group_key(item):
            label = str(item.get("label", ""))
            prefix = label.split(":", 1)[0].strip()
            if prefix in accessory_kinds:
                return f"accesorio:{prefix}"
            if label.startswith("referencia EXCLUSIVA de maquillaje"):
                return label
            if label.startswith("referencia de tatuaje"):
                return "tatuaje"
            return item["filename"]

        # Mantiene juntas las referencias consecutivas de una misma categoría
        # siempre que ambas partes sigan respetando el máximo de nueve.
        # La BASE cuenta como una de las 9 imágenes de cada paso:
        # Parte 1: mono/original + hasta 8 referencias.
        # Parte 2: resultado generado en Parte 1 + hasta 8 referencias.
        min_cut = max(1, total - 8)
        max_cut = min(8, total - 1)
        if min_cut > max_cut:
            raise ValueError(
                "No se pueden repartir las referencias en dos pasos de máximo 9 imágenes "
                "incluida la foto BASE."
            )
        cut = min(
            range(min_cut, max_cut + 1),
            key=lambda index: (
                reference_group_key(full_order[index - 1]) == reference_group_key(full_order[index]),
                abs(index - 8),
            ),
        )
        phase1_names = {item["filename"] for item in full_order[:cut]}
        phase2_names = {item["filename"] for item in full_order[cut:]}
        all_names = {item["filename"] for item in full_order}

        saved_slot_images = {key: slot.image for key, slot in self.slots.items()}
        saved_makeup = self.makeup_references
        saved_accessories = self.accessories
        saved_tattoos = self.tattoos
        saved_skin_reference = self.skin_reference_image

        variable_names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "hair_fantasy_var", "bangs_var",
            "hairstyle_var", "hair_length_var", "skin_tone_var", "skin_custom_var",
            "nail_length_var", "nail_shape_var", "nail_finish_var", "clothing_var",
            "upper_clothing_var", "lower_clothing_var", "bare_legs_var",
            "garment_length_var", "sleeves_var", "avoid_cleavage_var",
        )
        saved_vars = {name: getattr(self, name).get() for name in variable_names}
        saved_checks = {key: var.get() for key, var in self.check_vars.items()}
        saved_text = {
            "background_text": self.background_text.get(),
            "pose_text": self.pose_text.get(),
        }

        expression_keys = (
            "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
            "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
        )
        expression_source = self.expression_reference_key() if self.selected_expression_imports() else None
        expression_filename = FILE_NAMES.get(expression_source) if expression_source else None
        makeup_names = {item["filename"] for item in saved_makeup}

        def group_is_kept(filenames, keep_names, phase_number):
            has_original_reference = any(name in all_names for name in filenames)
            has_reference_here = any(name in keep_names for name in filenames)
            if phase_number == 1:
                return has_reference_here or not has_original_reference
            return has_reference_here

        def reset_var(name, value):
            getattr(self, name).set(value)

        def prepare_phase(keep_names, phase_number):
            for key, slot in self.slots.items():
                filename = FILE_NAMES.get(key)
                if filename and key != "base":
                    slot.image = saved_slot_images[key] if filename in keep_names else None

            self.makeup_references = [item for item in saved_makeup if item["filename"] in keep_names]
            self.accessories = [item for item in saved_accessories if item["filename"] in keep_names]
            self.tattoos = [item for item in saved_tattoos if item["filename"] in keep_names]
            self.skin_reference_image = (
                saved_skin_reference if "tono_piel_referencia.jpg" in keep_names else None
            )

            # Los ajustes escritos se aplican en la primera parte, salvo cuando
            # su fotografía de referencia pertenece a la segunda.
            if not group_is_kept(("ropa.jpg",), keep_names, phase_number):
                reset_var("clothing_var", "Otros")
            if not group_is_kept(("parte_arriba.jpg",), keep_names, phase_number):
                reset_var("upper_clothing_var", UPPER_CLOTHING_TYPES[0])
            if not group_is_kept(("parte_abajo.jpg",), keep_names, phase_number):
                reset_var("lower_clothing_var", LOWER_CLOTHING_TYPES[0])
            clothing_refs = ("ropa.jpg", "parte_arriba.jpg", "parte_abajo.jpg")
            if not group_is_kept(clothing_refs, keep_names, phase_number):
                reset_var("bare_legs_var", False)
                reset_var("garment_length_var", AUTO)
                reset_var("sleeves_var", AUTO)
                reset_var("avoid_cleavage_var", False)

            if not group_is_kept(("peinado.jpg",), keep_names, phase_number):
                reset_var("hair_color_var", AUTO)
                reset_var("hair_custom_var", "")
                reset_var("hair_fantasy_var", "Seleccionar tono")
                reset_var("bangs_var", AUTO)
                reset_var("hairstyle_var", AUTO)
                reset_var("hair_length_var", AUTO)

            if not group_is_kept(("tono_piel_referencia.jpg",), keep_names, phase_number):
                reset_var("skin_tone_var", SKIN_OPTIONS[0])
                reset_var("skin_custom_var", "")

            nail_refs = ("uñas_manos.jpg", "uñas_pies.jpg")
            if not group_is_kept(nail_refs, keep_names, phase_number):
                reset_var("nail_length_var", AUTO)
                reset_var("nail_shape_var", AUTO)
                reset_var("nail_finish_var", AUTO)

            if not group_is_kept(("pose.jpg",), keep_names, phase_number):
                self.pose_text.set("")
            if not group_is_kept(("fondo.jpg",), keep_names, phase_number):
                self.background_text.set("")

            # Los cambios corporales generales se realizan en la primera parte.
            if phase_number == 2:
                reset_var("chest_var", CHEST_OPTIONS[0])
                reset_var("figure_var", FIGURE_OPTIONS[0])
                reset_var("height_var", HEIGHT_OPTIONS[0])
                reset_var("build_var", BUILD_OPTIONS[0])
                reset_var("intensity_var", INTENSITY_OPTIONS[1])
                for key in ("sin_bulto", "maquillaje_natural", "sin_vello", "hombros", "sin_vello_facial", "piel_suave"):
                    if key in self.check_vars:
                        self.check_vars[key].set(False)
            elif makeup_names and not any(item["filename"] in keep_names for item in saved_makeup):
                self.check_vars["maquillaje_natural"].set(False)

            # Las importaciones de expresión viajan siempre con su fotografía fuente.
            if expression_filename is not None and expression_filename not in keep_names:
                for key in expression_keys:
                    self.check_vars[key].set(False)
            elif phase_number == 2 and expression_filename is None:
                for key in expression_keys:
                    self.check_vars[key].set(False)

        def build_phase(keep_names, phase_number):
            prepare_phase(keep_names, phase_number)
            prompt, order = self.build_prompt()
            expected = [item["filename"] for item in full_order
                        if item["filename"] in keep_names]
            actual = [item["filename"] for item in order]
            if actual != expected:
                raise RuntimeError(
                    f"El orden de referencias de la parte {phase_number} no coincide con el prompt original. "
                    f"Esperado: {expected}; obtenido: {actual}"
                )
            return prompt, order

        try:
            prompt1, order1 = build_phase(phase1_names, 1)
            prompt2, order2 = build_phase(phase2_names, 2)
        finally:
            for key, image in saved_slot_images.items():
                self.slots[key].image = image
            self.makeup_references = saved_makeup
            self.accessories = saved_accessories
            self.tattoos = saved_tattoos
            self.skin_reference_image = saved_skin_reference
            for name, value in saved_vars.items():
                getattr(self, name).set(value)
            for key, value in saved_checks.items():
                self.check_vars[key].set(value)
            self.background_text.set(saved_text["background_text"])
            self.pose_text.set(saved_text["pose_text"])

        brief = self.prompt_style_var.get().startswith("Breve")
        if brief:
            prompt1_lines = [
                line for line in prompt1.splitlines()
                if not line.startswith("ONE-PASS GENERATION — IMPORTANT:")
                and not line.startswith("SECONDARY INSPIRATION:")
                and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                and not (
                    "pose.jpg" in all_names and "pose.jpg" not in phase1_names
                    and line.startswith("- NATURAL POSE:")
                )
            ]
            prompt1_lines.append(
                "STEP 1 — INTERMEDIATE RESULT: apply only the changes and reference photographs included "
                "in this first part. Return exactly one complete, photorealistic image. This image will "
                "become the only BASE for Part 2; do not attempt changes whose references are reserved "
                "for the second part."
            )
            prompt2_lines = [
                line for line in prompt2.splitlines()
                if not line.startswith("ONE-PASS GENERATION — IMPORTANT:")
                and not line.startswith("SECONDARY INSPIRATION:")
                and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                and not (
                    "pose.jpg" not in phase2_names
                    and line.startswith("- NATURAL POSE:")
                )
            ]
            prompt2_lines = [
                line.replace("mono.jpg", "image 1 (the image generated in Part 1)")
                    .replace("original.jpg", "image 1 (the image generated in Part 1)")
                for line in prompt2_lines
                if not line.startswith("FOTO BASE:")
            ]
            prompt2_lines.insert(0,
                "STEP 2 — CONTINUE FROM PART 1. Use YOUR OWN MOST RECENTLY GENERATED FINAL IMAGE from Part 1 "
                "in this same conversation as the ONLY BASE image. You have already generated that image; retrieve "
                "and continue editing that result directly. The images attached with this Part 2 request are ONLY "
                "the additional visual references prepared for the remaining instructions; they are NOT the BASE. "
                "Apply those references only to their corresponding requested changes. Do not use or request the "
                "original photograph, do not treat a reference image as the BASE, and do not recreate the person "
                "from scratch. PRESERVE PART 1: keep the same identity, face, body proportions, clothing, hairstyle "
                "and every successful change from Part 1. Apply only the additional changes represented by the "
                "references attached in this second part. Explicit accessory replacement instructions in this part "
                "take priority over preserving the corresponding original accessory. If you cannot access your own "
                "final generated image from Part 1 in this conversation, say so explicitly instead of substituting "
                "another attached image."
            )
            prompt2_lines.append(
                "EXECUTE PART 2 NOW: edit image 1 (the Part 1 result) using only the references attached "
                "for this second part. Preserve all successful Part 1 changes and return one finished photograph. "
                "If image 1 is missing, ask for it; never substitute the original photo."
            )
        else:
            prompt1_lines = [
                line for line in prompt1.splitlines()
                if not line.startswith("ORDEN DIRECTA:")
                and not line.startswith("GENERACIÓN ÚNICA:")
                and not line.startswith("EJECUCIÓN Y ENTREGA:")
                and not line.startswith("SECONDARY INSPIRATION:")
                and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                and not (
                    "pose.jpg" in all_names and "pose.jpg" not in phase1_names
                    and line.startswith("POSE NATURAL:")
                )
            ]
            prompt1_lines.append(
                "PASO 1 — RESULTADO INTERMEDIO: aplica únicamente los cambios y las fotografías de referencia "
                "incluidos en esta primera parte. Devuelve una sola imagen completa y fotorrealista. Esa imagen "
                "será la única FOTO BASE de la parte 2; no intentes aplicar cambios cuyas referencias se han "
                "reservado para la segunda parte."
            )
            prompt2_lines = [
                line for line in prompt2.splitlines()
                if not line.startswith("ORDEN DIRECTA:")
                and not line.startswith("GENERACIÓN ÚNICA:")
                and not line.startswith("EJECUCIÓN Y ENTREGA:")
                and not line.startswith("SECONDARY INSPIRATION:")
                and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                and not (
                    "pose.jpg" not in phase2_names
                    and line.startswith("POSE NATURAL:")
                )
                and not line.startswith("FOTO BASE:")
            ]
            prompt2_lines = [
                line.replace("mono.jpg", "imagen 1 (resultado generado en la parte 1)")
                    .replace("original.jpg", "imagen 1 (resultado generado en la parte 1)")
                for line in prompt2_lines
            ]
            prompt2_lines.insert(0,
                "PASO 2 — CONTINUAR SOBRE LA IMAGEN GENERADA EN LA PARTE 1. Utiliza TU PROPIA ÚLTIMA IMAGEN "
                "FINAL GENERADA EN LA PARTE 1 de esta misma conversación como ÚNICA FOTO BASE. Tú mismo acabas "
                "de generar esa imagen; recupérala del historial de esta conversación y continúa editándola "
                "directamente. Las imágenes adjuntas en esta solicitud de Parte 2 son ÚNICAMENTE las referencias "
                "visuales adicionales preparadas para las instrucciones restantes; NO son la FOTO BASE. Utiliza "
                "cada referencia solo para el cambio que le corresponde. No utilices ni solicites la fotografía "
                "original, no confundas ninguna referencia con la FOTO BASE y no reconstruyas a la persona desde "
                "cero. CONSERVA LA PARTE 1: mantén la misma identidad, rostro, proporciones corporales, ropa, "
                "peinado y todos los cambios correctos de la primera parte. Aplica únicamente las modificaciones "
                "adicionales de esta segunda parte. Si no puedes acceder a tu propia imagen final generada en la "
                "Parte 1 dentro de esta conversación, dilo expresamente; no la sustituyas por otra imagen adjunta. "
                "Las instrucciones específicas de sustitución de accesorios de esta parte tienen prioridad "
                "sobre la conservación del accesorio original correspondiente."
            )
            prompt2_lines.append(
                "EJECUTA LA PARTE 2 AHORA: edita la imagen 1 (resultado de la parte 1) utilizando únicamente "
                "las referencias adjuntas de esta segunda parte. Conserva todos los cambios correctos de la parte 1 "
                "y devuelve una única fotografía final. Si falta la imagen 1, solicítala; nunca la sustituyas por "
                "la fotografía original."
            )

        return "\n".join(prompt1_lines), order1, "\n".join(prompt2_lines), order2

    def build_prompts_multi_phase(self, full_order=None):
        """Genera tantas partes como hagan falta, con hasta 8 referencias por parte."""
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            raise ValueError("El modo Solo uñas conserva su flujo de una sola fase.")

        if full_order is None:
            _full_prompt, full_order = self.build_prompt()
        total = len(full_order)
        if total <= 8:
            prompt, order = self.build_prompt()
            return [(prompt, order)]

        chunks = [full_order[index:index + 8] for index in range(0, total, 8)]
        all_names = {item["filename"] for item in full_order}
        saved_slot_images = {key: slot.image for key, slot in self.slots.items()}
        saved_makeup = self.makeup_references
        saved_accessories = self.accessories
        saved_tattoos = self.tattoos
        saved_skin_reference = self.skin_reference_image

        variable_names = (
            "chest_var", "figure_var", "height_var", "build_var", "intensity_var",
            "hair_color_var", "hair_custom_var", "hair_fantasy_var", "bangs_var",
            "hairstyle_var", "hair_length_var", "skin_tone_var", "skin_custom_var",
            "nail_length_var", "nail_shape_var", "nail_finish_var", "clothing_var",
            "upper_clothing_var", "lower_clothing_var", "bare_legs_var",
            "garment_length_var", "sleeves_var", "avoid_cleavage_var",
        )
        saved_vars = {name: getattr(self, name).get() for name in variable_names}
        saved_checks = {key: var.get() for key, var in self.check_vars.items()}
        saved_text = {
            "background_text": self.background_text.get(),
            "pose_text": self.pose_text.get(),
        }
        expression_keys = (
            "importar_sonrisa", "importar_mirada", "importar_inclinacion_actitud",
            "importar_cejas", "importar_apertura_ojos", "importar_mejillas",
        )
        expression_source = self.expression_reference_key() if self.selected_expression_imports() else None
        expression_filename = FILE_NAMES.get(expression_source) if expression_source else None

        def prepare_part(keep_names, part_number):
            for key, slot in self.slots.items():
                filename = FILE_NAMES.get(key)
                if filename and key != "base":
                    slot.image = saved_slot_images[key] if filename in keep_names else None
            self.makeup_references = [item for item in saved_makeup if item["filename"] in keep_names]
            self.accessories = [item for item in saved_accessories if item["filename"] in keep_names]
            self.tattoos = [item for item in saved_tattoos if item["filename"] in keep_names]
            self.skin_reference_image = saved_skin_reference if "tono_piel_referencia.jpg" in keep_names else None

            if "ropa.jpg" not in keep_names:
                self.clothing_var.set("Otros")
            if "parte_arriba.jpg" not in keep_names:
                self.upper_clothing_var.set(UPPER_CLOTHING_TYPES[0])
            if "parte_abajo.jpg" not in keep_names:
                self.lower_clothing_var.set(LOWER_CLOTHING_TYPES[0])
            if not any(name in keep_names for name in ("ropa.jpg", "parte_arriba.jpg", "parte_abajo.jpg")):
                self.bare_legs_var.set(False)
                self.garment_length_var.set(AUTO)
                self.sleeves_var.set(AUTO)
                self.avoid_cleavage_var.set(False)

            if "peinado.jpg" not in keep_names:
                self.hair_color_var.set(AUTO)
                self.hair_custom_var.set("")
                self.hair_fantasy_var.set("Seleccionar tono")
                self.bangs_var.set(AUTO)
                self.hairstyle_var.set(AUTO)
                self.hair_length_var.set(AUTO)
            if "tono_piel_referencia.jpg" not in keep_names:
                self.skin_tone_var.set(SKIN_OPTIONS[0])
                self.skin_custom_var.set("")
            if not any(name in keep_names for name in ("uñas_manos.jpg", "uñas_pies.jpg")):
                self.nail_length_var.set(AUTO)
                self.nail_shape_var.set(AUTO)
                self.nail_finish_var.set(AUTO)
            if "pose.jpg" not in keep_names and part_number > 1:
                self.pose_text.set("")
            if "fondo.jpg" not in keep_names and part_number > 1:
                self.background_text.set("")

            # Los ajustes corporales generales se aplican solo en la primera parte.
            if part_number > 1:
                self.chest_var.set(CHEST_OPTIONS[0])
                self.figure_var.set(FIGURE_OPTIONS[0])
                self.height_var.set(HEIGHT_OPTIONS[0])
                self.build_var.set(BUILD_OPTIONS[0])
                self.intensity_var.set(INTENSITY_OPTIONS[1])
                for key in ("sin_bulto", "maquillaje_natural", "sin_vello", "hombros", "sin_vello_facial", "piel_suave"):
                    if key in self.check_vars:
                        self.check_vars[key].set(False)

            if expression_filename is not None and expression_filename not in keep_names:
                for key in expression_keys:
                    self.check_vars[key].set(False)
            elif part_number > 1 and expression_filename is None:
                for key in expression_keys:
                    self.check_vars[key].set(False)

        def build_part(chunk, part_number):
            keep_names = {item["filename"] for item in chunk}
            prepare_part(keep_names, part_number)
            prompt, order = self.build_prompt()
            expected = [item["filename"] for item in full_order if item["filename"] in keep_names]
            actual = [item["filename"] for item in order]
            if actual != expected:
                raise RuntimeError(
                    f"El orden de referencias de la parte {part_number} no coincide con el prompt original. "
                    f"Esperado: {expected}; obtenido: {actual}"
                )
            return prompt, order, keep_names

        parts = []
        try:
            for part_number, chunk in enumerate(chunks, start=1):
                prompt, order, keep_names = build_part(chunk, part_number)
                brief = self.prompt_style_var.get().startswith("Breve")
                if brief:
                    lines = [
                        line for line in prompt.splitlines()
                        if not line.startswith("ONE-PASS GENERATION — IMPORTANT:")
                        and not line.startswith("SECONDARY INSPIRATION:")
                        and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                    ]
                    if "pose.jpg" not in keep_names and part_number > 1:
                        lines = [line for line in lines if not line.startswith("- POSE") and not line.startswith("- NATURAL POSE")]
                    if part_number == 1:
                        lines.append(
                            "STEP 1 — INTERMEDIATE RESULT: apply only the changes and reference photographs included "
                            "in this part. Return one complete photorealistic image. This image becomes the BASE "
                            "for Part 2; do not apply changes whose references are reserved for later parts."
                        )
                    else:
                        lines = [
                            line.replace("mono.jpg", f"image 1 (the result generated in Part {part_number - 1})")
                                .replace("original.jpg", f"image 1 (the result generated in Part {part_number - 1})")
                            for line in lines if not line.startswith("FOTO BASE:")
                        ]
                        lines.insert(0,
                            f"PART {part_number} — CONTINUE FROM PART {part_number - 1}. Use your own most recently "
                            f"generated final image from Part {part_number - 1} in this same conversation as the ONLY BASE. "
                            "The attached files in this request are only the additional references for this part, not the BASE. "
                            "Preserve the same identity, face, body proportions and all successful previous changes. "
                            "Apply only the instructions and references included in this part. Do not recreate the person "
                            "from scratch or substitute an attached reference for the previous result."
                        )
                        lines.append(
                            f"EXECUTE PART {part_number}: edit the previous part's generated image using only the references "
                            "attached for this part. Preserve all prior successful changes and return one image. "
                            "If the previous result is unavailable in this conversation, ask for it; never use the original photo instead."
                        )
                else:
                    lines = [
                        line for line in prompt.splitlines()
                        if not line.startswith("ORDEN DIRECTA:")
                        and not line.startswith("GENERACIÓN ÚNICA:")
                        and not line.startswith("EJECUCIÓN Y ENTREGA:")
                        and not line.startswith("SECONDARY INSPIRATION:")
                        and not line.startswith("INSPIRACIÓN SECUNDARIA:")
                    ]
                    if "pose.jpg" not in keep_names and part_number > 1:
                        lines = [line for line in lines if not line.startswith("POSE NATURAL:") and not line.startswith("POSE CORPORAL")]
                    if part_number == 1:
                        lines.append(
                            "PASO 1 — RESULTADO INTERMEDIO: aplica únicamente los cambios y las fotografías de referencia "
                            "incluidos en esta primera parte. Devuelve una sola imagen completa y fotorrealista. Esa imagen "
                            "será la única FOTO BASE de la parte 2; no intentes aplicar cambios cuyas referencias se han "
                            "reservado para partes posteriores."
                        )
                    else:
                        lines = [
                            line.replace("mono.jpg", f"imagen 1 (resultado generado en la parte {part_number - 1})")
                                .replace("original.jpg", f"imagen 1 (resultado generado en la parte {part_number - 1})")
                            for line in lines if not line.startswith("FOTO BASE:")
                        ]
                        lines.insert(0,
                            f"PARTE {part_number} — CONTINUAR SOBRE EL RESULTADO DE LA PARTE {part_number - 1}. "
                            f"Utiliza TU PROPIA ÚLTIMA IMAGEN FINAL GENERADA EN LA PARTE {part_number - 1} de esta misma "
                            "conversación como ÚNICA FOTO BASE. Las imágenes adjuntas en esta solicitud son solo las "
                            "referencias adicionales de esta parte, no la FOTO BASE. Conserva la misma identidad, rostro, "
                            "proporciones y todos los cambios correctos de las partes anteriores. Aplica únicamente las "
                            "instrucciones y referencias de esta parte; no reconstruyas a la persona desde cero ni sustituyas "
                            "el resultado anterior por una referencia adjunta."
                        )
                        lines.append(
                            f"EJECUTA LA PARTE {part_number}: edita la imagen generada en la parte anterior utilizando "
                            "únicamente las referencias adjuntas de esta parte. Conserva todos los cambios previos y "
                            "devuelve una sola imagen. Si falta el resultado anterior en esta conversación, solicítalo; "
                            "nunca lo sustituyas por la fotografía original."
                        )
                parts.append(("\n".join(lines), order))
        finally:
            for key, image in saved_slot_images.items():
                self.slots[key].image = image
            self.makeup_references = saved_makeup
            self.accessories = saved_accessories
            self.tattoos = saved_tattoos
            self.skin_reference_image = saved_skin_reference
            for name, value in saved_vars.items():
                getattr(self, name).set(value)
            for key, value in saved_checks.items():
                self.check_vars[key].set(value)
            self.background_text.set(saved_text["background_text"])
            self.pose_text.set(saved_text["pose_text"])

        return parts

    # ------------------------------------------------------------------
    # MENSAJE BREVE (en inglés): mismas instrucciones, mucho menos texto
    def _en(self, table, value):
        return table.get(value, "") if value and value != AUTO else ""

    def output_format_line_en(self):
        if self.output_format_var.get().startswith("PNG"):
            return ("Deliver the final image as a lossless PNG file, with no watermark and no reduction in "
                    "resolution. If the format can't be chosen, use the highest quality available.")
        return ("Deliver the final image as a JPEG file at maximum quality (100%, no extra compression, 4:4:4 "
                "chroma, no watermark, no reduction in resolution). If the format can't be chosen, use the "
                "highest quality available.")

    def closing_lines_en(self, base_w, base_h):
        return [
            "ONE-PASS GENERATION — IMPORTANT: use the BASE photo and ALL attached category references together in this single editing request. Apply all selected changes at once and return exactly ONE final photograph. Do not split the task into Part 1/Part 2, do not create an intermediate image and do not ask for a second turn.",
            "Output a single highly photorealistic, natural-looking edited photograph, not an illustration or beauty-filtered image.",
            "Preserve realistic skin texture, natural facial asymmetry, believable anatomy, material behavior, reflections, shadows and camera perspective. Avoid plastic-looking skin, excessive retouching, artificial proportions, oversharpening and CGI appearance.",
            f"Keep the same orientation and framing as the first image, at least {base_w}×{base_h} pixels (or higher).",
            self.output_format_line_en(),
            "EXECUTE THE EDIT NOW: use the image generation/editing tool on the attached files and return the actual finished image. Do not offer to write or optimize another prompt. If the attachments are missing or inaccessible, explicitly ask the user to attach the listed image files; do not pretend to have them.",
            "Respect the selected output format above (PNG lossless or maximum-quality JPEG) whenever the image tool supports it. If the tool cannot control file encoding, still return the generated image itself at the highest native resolution and quality available; never claim a format was produced if it was not.",
        ]

    def adjustment_lines_en(self):
        out = []
        sizes = {"Pequeño": "small", "Mediano": "medium", "Grande": "large"}
        chest = self.chest_var.get()
        if chest in sizes:
            out.append(f"- BUST: give the person a natural-looking {sizes[chest]} bust, shaped realistically under the clothing.")
        figs = {"Cintura más marcada": "a more defined, narrower waist", "Caderas más anchas": "wider, fuller hips",
                "Reloj de arena": "an hourglass figure (defined waist with fuller hips)"}
        if self.figure_var.get() in figs:
            out.append(f"- FIGURE: give the person {figs[self.figure_var.get()]}, realistic and proportionate.")
        height = self.height_var.get()
        if height == "Más alto/a":
            out.append("- HEIGHT: make the person look slightly taller by subtly adjusting overall proportions; do not distort head, hands or limbs.")
        elif height == "Más bajo/a":
            out.append("- HEIGHT: make the person look slightly shorter by subtly adjusting overall proportions; do not distort head, hands or limbs.")
        builds = {"Más delgado/a": "a slimmer, more streamlined build", "Más corpulento/a": "a sturdier, fuller build",
                  "Más musculoso/a": "a more muscular, defined build, without exaggeration"}
        if self.build_var.get() in builds:
            out.append(f"- BUILD: give the person {builds[self.build_var.get()]}.")
        has_body_adjustments = (
            chest in sizes
            or self.figure_var.get() in figs
            or height in ("Más alto/a", "Más bajo/a")
            or self.build_var.get() in builds
            or self.check_vars["hombros"].get()
        )
        v = self.check_vars
        if v["sin_vello_facial"].get():
            out.append("- COMPLETE FACIAL SHAVE: completely remove facial hair from the beard area, moustache, goatee, chin, cheeks, jawline and sideburns. Do not merely remove visible hair: also eliminate grey, bluish or dark beard shadow, follicle dots and any texture or tone suggesting freshly shaved stubble. Leave only these facial-hair growth areas clean, smooth and even, with a natural skin tone and a delicately softened/feminized appearance, without changing the person’s identity, facial shape or structure. Do not smooth or retouch the rest of the face.")
        if v["sin_bulto"].get():
            out.append("- SILHOUETTE: make the groin area under the clothing look smooth and flat, with no visible bulge.")
        if v["sin_vello"].get():
            out.append("- BODY HAIR: remove visible hair from the arms, legs and other visible skin, leaving smooth natural-looking skin.")
        if v["piel_suave"].get():
            out.append("- SKIN: make the skin look soft, smooth and even, while keeping it realistic.")
        if v["maquillaje_natural"].get() and not getattr(self, "makeup_references", []):
            out.append("- NATURAL FEMININE MAKEUP: apply subtle everyday feminine makeup with a light realistic complexion, a touch of soft blush, gently defined eyes and brows, and a natural lip tint. Keep it understated and preserve realistic skin texture.")
        if v["hombros"].get():
            out.append("- SHOULDERS: make the shoulders slightly narrower and softer, keeping the anatomy natural.")
        if has_body_adjustments:
            level = {
                "Sutil": "subtle",
                "Moderada": "moderate",
                "Marcada": "pronounced but still natural",
            }.get(self.intensity_var.get(), "moderate")
            out.append(f"Apply all selected body adjustments with {level} intensity, without distorting the anatomy.")
        return out

    def build_prompt_brief(self):
        """Mensaje corto con la estructura del que funcionó: misma información, menos reglas."""
        base = self.slots["base"].image
        base_w, base_h = base.size
        hand = self.base_is_normal and self.base_description.lower() == "solo uñas"
        base_filename = "original.jpg" if self.base_is_normal else "mono.jpg"
        order = []

        def ref(key_or_name, label, image):
            order.append({"filename": key_or_name, "label": label, "image": image})
            return len(order) + 1

        extra = self.extra.get("1.0", "end").strip()
        lines = []

        # ---- Modo exclusivo de uñas: cualquier fotografía BASE y dos referencias independientes
        if hand:
            lines.append(
                f"Edit the FIRST image ({base_filename}) directly. It may be ANY original photograph, "
                "not necessarily a close-up of a hand. Preserve the exact scene, person, identity, "
                "anatomy, pose, framing, clothing, background, perspective and lighting. Modify ONLY "
                "the fingernails and/or toenails that are naturally visible in the BASE photo. "
                "Never invent, add, reconstruct, reveal or reposition hands, feet or toes; never change "
                "the pose or crop to expose hidden nails."
            )
            if self.slots["unas_manos"].image is not None:
                n = ref(FILE_NAMES["unas_manos"], NAMES["unas_manos"], self.slots["unas_manos"].image)
                lines.append(
                    f"- FINGERNAILS: reproduce the exact design from image {n} ({FILE_NAMES['unas_manos']}): "
                    "each nail's individual color, pattern, artwork, lines, decoration, placement, finish, "
                    "texture and visible small details. Do not simplify, omit, rearrange, mirror, invent "
                    "or reinterpret the design. Do not copy the reference hand, fingers or skin."
                )
            else:
                lines.append("- FINGERNAILS: do not create a new design; preserve the BASE fingernails unchanged.")
            if self.slots["unas_pies"].image is not None:
                n = ref(FILE_NAMES["unas_pies"], NAMES["unas_pies"], self.slots["unas_pies"].image)
                lines.append(
                    f"- TOENAILS: reproduce the exact separate design from image {n} ({FILE_NAMES['unas_pies']}): "
                    "each nail's individual color, pattern, artwork, lines, decoration, placement, finish, "
                    "texture and visible small details. Do not simplify, omit, rearrange, mirror, invent "
                    "or reinterpret it. Do not copy the reference feet, toes or skin, and never transfer "
                    "the fingernail design to the toenails or vice versa."
                )
            else:
                lines.append("- TOENAILS: do not create a new design; preserve the BASE toenails unchanged.")
            bits = [b for b in (
                f"length: {self._en(NAIL_LENGTH_EN, self.nail_length_var.get())}" if self._en(NAIL_LENGTH_EN, self.nail_length_var.get()) else "",
                f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}" if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
                f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}" if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
            ) if b]
            if bits:
                lines.append(f"- HAND NAIL SETTINGS ONLY (do not override the feet reference): {', '.join(bits)}.")
            lines.append(
                "PHOTOGRAPHIC REALISM: retain natural skin texture, visible pores and subtle tone variations; "
                "preserve fine hair and small natural imperfections. Integrate polish and nail art onto each "
                "curved nail surface with natural edges, realistic reflections, soft shadows and lighting "
                "consistent with the original environment. No sticker effect, cut-out edges, plastic skin, "
                "beauty filter or artificial over-smoothing. Keep details sharp; do not add artificial motion blur."
            )
            if extra:
                lines.append(f"Additional instructions from the user: {extra}")
            lines.extend(self.closing_lines_en(base_w, base_h))
            return "\n".join(lines), order

        # ---- Modo persona
        lines.append(
            f"MY OWN PHOTO — VIRTUAL CLOTHING TRY-ON: the BASE image ({base_filename}) shows me. I am using this app to try on the selected clothes virtually and preview how they look on me, as in a personal fitting room or fashion catalogue. Edit my own photograph for this clothing try-on; do not create a different person. "
            "Keep my recognizable identity, face and natural physical characteristics. The additional images are separate visual references, each used only for its assigned purpose."
        )
        if self.base_is_normal:
            old_clothes = "current clothes"
        else:
            old_clothes = "chroma suit"
        adj = self.adjustment_lines_en()
        tone = self.skin_tone_var.get()
        tone_changes = (tone in ("Más claro", "Más oscuro")
                        or (tone == "Personalizado" and self.skin_reference_image is not None))
        if tone_changes:
            lines.append("Preserve the person's identity and body proportions except for selected adjustments. Change skin tone only as explicitly selected.")
        else:
            lines.append("Preserve the person's identity, natural skin tone and body proportions except for explicitly selected adjustments.")
        lines.append("Only change what is listed below.")
        lines.append("BASE IDENTITY: preserve the same recognizable person, facial features, expression and natural anatomy. Use references only for the visual changes requested.")
        lines.append("ANATOMY PRIORITY: preserve the BASE person's natural anatomy, body shape and proportions unless a specific body change is explicitly selected in the app. Apply every selected anatomical adjustment accurately; never flatten, reduce, enlarge, masculinize or otherwise alter an unselected feature. Fit the clothing to the resulting anatomy, not the other way around.")
        lines.append("PHONE OBSTRUCTION: if a mobile phone in the BASE photo covers any part of the face, remove only the phone and naturally reconstruct the hidden facial area from the visible features. Preserve identity, proportions and expression. If it does not cover the face, leave it unchanged.")
        if adj:
            lines.append("SELECTED APP SETTINGS: apply every enabled option and body adjustment at its chosen intensity. These explicit settings take priority over conflicting proportions in references; preserve all unselected characteristics from the BASE photo.")
        lines.append(
            "PHOTOGRAPHIC REALISM — APPLY TO THE ENTIRE COMPOSITION: the final result must look like an authentic, "
            "spontaneous camera photograph (smartphone or DSLR), not an AI-polished render, beauty-filter image or "
            "catalogue-perfect composite. Preserve natural skin texture with visible pores when resolution allows, "
            "subtle uneven tone, fine body hair and minor real-life imperfections; retain believable hair texture, "
            "individual loose strands and slight natural irregularity. Keep fabrics, seams, hair, hands, fingers, "
            "nails, feet and all small details with organic edges and material-specific texture. Integrate every edit "
            "with the BASE scene's actual perspective, scale, ambient light, reflections, soft shadows and exposure. "
            "Allow subtle natural camera grain only when appropriate; avoid excessive sharpening, plastic skin, "
            "uniform smoothing, artificial symmetry, sticker-like details, cut-out edges and synthetic gloss. "
            "Do not add motion blur or reduce detail unless it is genuinely present in the BASE photograph."
        )
        if (self.slots["ropa"].image is not None or self.slots["parte_arriba"].image is not None
                or (self.slots["parte_abajo"].image is not None and not self.bare_legs_requested())):
            lines.append("GARMENT FIDELITY: reproduce the visible cut, fit, colors, material and construction of the selected clothing references. Keep unclear or hidden details simple rather than guessing.")
        if self.accessories or self.tattoos:
            lines.append("ACCESSORY FIDELITY: reproduce only the selected items, in their specified locations and realistic scale.")
        if self.accessories:
            lines.append("ACCESSORY VISIBILITY: show each selected accessory only when its exact location is naturally visible in the final pose and framing. If clothing, hair, the pose or the crop hides it, omit it. Never change the person's pose, clothing, anatomy or framing merely to reveal an accessory.")
        if self.slots["pose"].image is not None or self.pose_text.get().strip() or self.bare_legs_requested():
            lines.append("NATURAL PHYSICAL INTEGRATION: adapt the selected pose and clothing to the BASE person's real anatomy and balance.")
        if self.slots["peinado"].image is not None:
            lines.append("HAIR FIDELITY: follow the selected hair reference and settings without inventing unseen details. A color change must not alter hairstyle structure.")
        elif self.hair_description() or self.hair_color_var.get() not in ("Automático", AUTO):
            lines.append("HAIR SETTINGS: apply only the selected hair changes. Preserve the BASE hairstyle structure and all hair characteristics that were not selected for change.")

        # Ropa: no generar un conjunto genérico si ya hay referencias específicas
        # para las prendas superior/inferior.
        ctype = self.clothing_var.get() or "Otros"
        bits = [b for b in (
            f"length: {self._en(GARMENT_LENGTH_EN, self.garment_length_var.get())}" if self._en(GARMENT_LENGTH_EN, self.garment_length_var.get()) else "",
            f"sleeves: {self._en(SLEEVE_EN, self.sleeves_var.get())}" if self._en(SLEEVE_EN, self.sleeves_var.get()) else "",
        ) if b]
        has_upper = self.slots["parte_arriba"].image is not None
        has_lower = self.slots["parte_abajo"].image is not None
        text = None
        if self.bare_legs_requested() and self.slots["ropa"].image is not None:
            n = ref(FILE_NAMES["ropa"], NAMES["ropa"], self.slots["ropa"].image)
            if self.clothing_var.get() == "Body":
                text = f"- GENERAL CLOTHING — BODY: use image {n} ({FILE_NAMES['ropa']}) as the complete outfit reference. Describe it as a one-piece athletic bodysuit only when that genuinely matches the visible garment. Preserve its exact cut, fabric, texture, neckline, straps, fit, opacity, finish and coverage; do not turn it into a dress, tunic, jumpsuit, costume or cosplay. Leave the legs uncovered from the garment's actual edge, without adding trousers, leggings, tights or other lower-body covering. Do not copy the reference person's identity or background."
            else:
                text = f"- GENERAL CLOTHING — SWIMWEAR: use image {n} ({FILE_NAMES['ropa']}) as the exact swimwear reference. If the visible garment is a bikini, identify and preserve it unequivocally as a two-piece beach/pool swimsuit, regardless of the scene, pose, setting or activity. It is NOT panties, briefs, underwear, lingerie or a spa/depilation outfit; never reinterpret or replace the bikini bottom as ordinary underwear. Preserve the actual bikini design, top and bottom, cut, coverage, colors, fabric, fit, straps, ties, seams and details. If the reference is a one-piece swimsuit, keep it one-piece. Leave the legs uncovered from the garment's actual edge, without adding trousers, leggings, tights or other lower-body covering. Do not copy the reference person's identity or background."
            if bits:
                text += f" Selected garment details: {', '.join(bits)}."
        elif self.slots["ropa"].image is not None:
            n = ref(FILE_NAMES["ropa"], NAMES["ropa"], self.slots["ropa"].image)
            text = f"- CLOTHING: use image {n} ({FILE_NAMES['ropa']}) for the complete outfit. Reproduce its visible garment types, cut, colors, fabric, texture and details, fitting them naturally to the BASE person's anatomy. Do not copy the reference person's identity or background."
            if ctype != "Otros":
                text += f" Garment type: {CLOTHING_EN.get(ctype, ctype)}."
            if bits:
                text += f" Selected garment details: {', '.join(bits)}."
        elif not has_upper and not has_lower:
            text = f"- CLOTHING: replace the {old_clothes} with {CLOTHING_EN.get(ctype, 'an appropriate outfit')}"
            text += f" ({', '.join(bits)})." if bits else "."
        if text:
            if self.avoid_cleavage_var.get():
                text += " Use a closed, modest neckline."
            lines.append(text)
        if has_upper:
            n = ref(FILE_NAMES["parte_arriba"], NAMES["parte_arriba"], self.slots["parte_arriba"].image)
            upper_type_label = self.upper_clothing_var.get()
            upper_line = f"- UPPER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_arriba']}) only for the upper garment ({upper_type_label}). Reproduce its visible cut, neckline, sleeves or straps, length, fit, color, fabric, texture and details. Treat Body as an ordinary upper-body garment, without the special general-clothing Body rule or bare-leg instructions."
            lines.append(upper_line)
        if has_upper and not has_lower and not self.bare_legs_requested():
            lines.append("- LOWER-BODY COVERAGE: keep the legs naturally covered with a simple, neutral lower garment that completes the selected upper garment. Use other attached references as secondary inspiration when available; do not invent elaborate details.")
        if self.bare_legs_requested():
            if self.clothing_var.get() == "Body":
                lines.append("- GENERAL BODY OUTFIT COMPOSITION: reproduce the ROPA GENERAL Body reference faithfully as a one-piece athletic bodysuit only when the visible design supports that classification. Preserve its exact design, color, fabric, cut, neckline, straps, fit, finishes and actual coverage. Leave the legs uncovered from the garment's actual edge; do not add lower-body clothing.")
            else:
                lines.append("- GENERAL SWIMWEAR OUTFIT COMPOSITION: reproduce the ROPA GENERAL swimwear reference faithfully. If it is a bikini, keep it a bikini swimsuit for beach/pool use, not panties, briefs, underwear, lingerie or a spa/depilation outfit, whatever the scene or activity. Preserve its exact design and actual coverage. Leave the legs uncovered from the garment's actual edge; do not add lower-body clothing.")
            lines.append("Preserve the BASE person's identity, silhouette and proportions except for explicitly selected adjustments. Keep the composition natural and balanced, and preserve footwear and all other elements specified by their respective references.")
        elif has_lower:
            n = ref(FILE_NAMES["parte_abajo"], NAMES["parte_abajo"], self.slots["parte_abajo"].image)
            lines.append(f"- LOWER-BODY CLOTHING: use image {n} ({FILE_NAMES['parte_abajo']}) only for the lower garment ({self.lower_clothing_var.get()}). Reproduce its visible cut, waist, length, fit, color, fabric, texture and details.")

        # Pelo
        color = self.hair_color_var.get()
        if color == "Personalizado":
            color_en = f"approximately {self.hair_custom_var.get().strip()}" if self.hair_custom_var.get().strip() else ""
        elif color == "Fantasía":
            fantasy_tone = self.hair_fantasy_var.get().strip()
            color_en = (
                f"fantasy shade {fantasy_tone}"
                if fantasy_tone and fantasy_tone != "Seleccionar tono"
                else "a suitable fantasy hair color chosen freely, with no preset shade"
            )
        else:
            color_en = self._en(HAIR_COLOR_EN, color)
        bits = [b for b in (
            f"bangs: {self._en(BANGS_EN, self.bangs_var.get())}" if self._en(BANGS_EN, self.bangs_var.get()) else "",
            f"style: {self._en(HAIRSTYLE_EN, self.hairstyle_var.get())}" if self._en(HAIRSTYLE_EN, self.hairstyle_var.get()) else "",
            f"length: {self._en(HAIR_LENGTH_EN, self.hair_length_var.get())}" if self._en(HAIR_LENGTH_EN, self.hair_length_var.get()) else "",
        ) if b]
        if self.slots["peinado"].image is not None:
            n = ref(FILE_NAMES["peinado"], NAMES["peinado"], self.slots["peinado"].image)
            what = "cut, length, texture" if color_en else "cut, length, color, texture"
            text = f"- HAIRSTYLE — EXACT REFERENCE MATCH: inspect image {n} ({FILE_NAMES['peinado']}) and reproduce the hairstyle as faithfully as possible on the BASE person. Preserve the EXACT same hairstyle layout and direction shown in the reference: which side the parting is on, the precise parting line, which side the hair falls toward, the direction and sweep of the fringe/front strands, asymmetry, volume distribution, silhouette, length, layers, texture and wave/curl pattern. If the reference has long hair swept to the LEFT or RIGHT, it MUST remain swept to that same side in the result. NEVER mirror, flip, reverse, swap sides, re-part, re-sweep, center-part, or creatively reinterpret the hairstyle. Do not move the parting or change the direction of the hair even if another arrangement seems more balanced. Treat the reference as a strict visual blueprint, not loose inspiration. Do not invent strands, layers, volume, length, partings, separations or details that are not clearly visible in the reference; reproduce only what can actually be seen. Change only what is necessary to fit the BASE person's head and perspective; do not copy the reference person's face, identity or background."
        elif bits or color_en:
            text = "- HAIRSTYLE: restyle the person's hair as described."
        else:
            text = ""
        if text:
            if color_en:
                text += f" Hair color: {color_en}. Hair color changes must affect only color, never hairstyle structure, cut, length, volume, parting, direction or arrangement."
            if bits:
                text += f" These details take priority over the reference: {', '.join(bits)}."
            lines.append(text)

        # Uñas
        bits = [b for b in (
            f"length: {self._en(NAIL_LENGTH_EN, self.nail_length_var.get())}" if self._en(NAIL_LENGTH_EN, self.nail_length_var.get()) else "",
            f"shape: {self._en(NAIL_SHAPE_EN, self.nail_shape_var.get())}" if self._en(NAIL_SHAPE_EN, self.nail_shape_var.get()) else "",
            f"finish: {self._en(NAIL_FINISH_EN, self.nail_finish_var.get())}" if self._en(NAIL_FINISH_EN, self.nail_finish_var.get()) else "",
        ) if b]
        gloves_selected = any(item.get("kind") == "Guantes" for item in self.accessories)
        if self.slots["unas_manos"].image is not None and not gloves_selected:
            n = ref(FILE_NAMES["unas_manos"], NAMES["unas_manos"], self.slots["unas_manos"].image)
            text = f"- FINGERNAILS: apply the design (shape, length, color, pattern) shown in image {n} ({FILE_NAMES['unas_manos']}) to the person's fingernails only, if visible."
            if bits:
                text += f" These details take priority over the reference: {', '.join(bits)}."
            lines.append(text)
        elif bits and not gloves_selected:
            lines.append(f"- FINGERNAILS: give the person's fingernails this look: {', '.join(bits)} (only if visible).")
        if self.slots["unas_pies"].image is not None:
            n = ref(FILE_NAMES["unas_pies"], NAMES["unas_pies"], self.slots["unas_pies"].image)
            lines.append(f"- TOENAILS: use image {n} ({FILE_NAMES['unas_pies']}) only as the toenail design reference, if visible. Preserve the BASE person's natural toenail length, size and shape exactly; do not lengthen, extend, reshape or otherwise alter the toenails. Do not transfer this design to fingernails or other areas.")
        lines.append("FOOTWEAR PRIORITY: the selected footwear takes precedence over toenail styling. If shoes cover the toes, keep the shoes on and do not expose, uncover or reshape the feet to show toenails. Apply toenail details only to toes that are naturally visible.")

        # Fondo y pose
        bg_text = self.background_text.get().strip()
        if self.slots["fondo"].image is not None:
            n = ref(FILE_NAMES["fondo"], NAMES["fondo"], self.slots["fondo"].image)
            text = f"- BACKGROUND: inspect image {n} ({FILE_NAMES['fondo']}) and use ONLY its environment: room/location, wall and floor details, furniture, objects, colors, layout, perspective, camera viewpoint and lighting mood. Recreate the scene and composition as faithfully as possible, preserving spatial arrangement, object placement, architecture, perspective, camera viewpoint and framing. Do not redesign, simplify or move elements; do not copy people or clothing from the reference."
            if bg_text:
                text += f" Also follow this description: {bg_text}."
            lines.append(text + f" Adjust the lighting, shadows and color on the person so it looks natural and photorealistic. Do not copy any people that appear in image {n}.")
        elif bg_text:
            lines.append(f"- BACKGROUND: place the person in this setting: {bg_text}. Adjust the lighting, shadows and color on the person so it looks natural and photorealistic.")
        pose_text = self.pose_text.get().strip()
        if self.slots["pose"].image is not None:
            n = ref(FILE_NAMES["pose"], NAMES["pose"], self.slots["pose"].image)
            text = f"- POSE — STRICT REFERENCE MATCH: use image {n} ({FILE_NAMES['pose']}) as the authoritative visual reference. Reproduce faithfully the exact body position, orientation, posture, torso angle, weight distribution, hip/shoulder alignment, arm and hand placement, leg position, foot direction and head angle visible in that image. Do not reinterpret, simplify, approximate or substitute the pose. Adapt it only as physically necessary to the BASE person's anatomy and proportions; preserve the pose's direction and composition even when the outfit is a Body with bare legs. Do not copy the reference person's identity, face, body shape, clothes or background."
            if pose_text:
                text += f" Also follow this description: {pose_text}."
            lines.append(text + " Use that image only as a pose reference: do not copy that person's face, body, clothes or background.")
        elif pose_text:
            lines.append(f"- POSE: change the person's pose to this: {pose_text}.")

        # Calzado y maquillaje
        if self.slots["calzado"].image is not None:
            n = ref(FILE_NAMES["calzado"], NAMES["calzado"], self.slots["calzado"].image)
            lines.append(f"- SHOES: inspect image {n} ({FILE_NAMES['calzado']}) and take ONLY the footwear design: shoe/sandal type, color, material, straps, heel/sole, buckles and visible details. Fit it correctly to the BASE person's feet and pose; do not copy anything else from the reference.")
        for item in getattr(self, "makeup_references", []):
            n = ref(item["filename"], f'makeup reference · {item["category"]}', item["image"])
            lines.append(
                f"- MAKEUP — {item['category'].upper()}: use image {n} ({item['filename']}) exclusively for this category. "
                + self.makeup_reference_instruction_en(item["category"])
                + " Preserve the BASE person's exact facial identity, anatomy, natural skin tone and proportions; adapt the cosmetics to the BASE face without reshaping any feature. Do not copy the reference person's face or identity."
            )

        # Accesorios y tatuajes son categorías independientes.
        bracelet_positions = []
        for item in self.accessories:
            n = ref(item["filename"], f'{item["kind"]}: {item["label"]}', item["image"])
            lines.append(self._accessory_prompt_en(item, n))
            if item.get("kind") == "Pulseras":
                bracelet_positions.append(
                    f"image {n} ({item['filename']}): {item.get('location', '').strip() or 'position unspecified'}"
                )
        if bracelet_positions:
            lines.append(
                "BRACELET DISTRIBUTION — COORDINATE ALL SELECTED BRACELETS TOGETHER: "
                + "; ".join(bracelet_positions)
                + ". Treat this list as one combined placement map. First identify the model's own left and right "
                "wrists, then place EACH referenced bracelet only on its assigned wrist. Different references "
                "assigned to opposite wrists must remain on opposite wrists; never gather all bracelets on one "
                "wrist, swap their sides, merge their designs or duplicate them. 'Left' and 'right' always mean "
                "the person's own anatomical sides, not the viewer's."
            )
        for item in self.tattoos:
            n = ref(item["filename"], f'tattoo reference · {item.get("location") or "location not specified"}', item["image"])
            location = item.get("location", "").strip()
            if location:
                lines.append(f'- TATTOO: use image {n} ({item["filename"]}) as the exact design reference and place it only on {location}. Preserve the design, proportions and orientation; adapt it naturally to the skin surface, perspective, body curvature and lighting. Determine the FINAL POSE first: use the supplied pose photo when present; otherwise infer a coherent pose from the BASE and the other references. Visually identify whether the exact selected body location ({location}) is actually visible in that final pose and frame. Apply the tattoo only there if visible and uncovered; if hidden by clothing/hair, turned away, cropped out or not discernible, omit it. Never move it to another body part, duplicate it, or change a selected pose merely to show the tattoo.')
            else:
                lines.append(f'- TATTOO: use image {n} ({item["filename"]}) as a design reference, but do not place it until its body location is clear; do not invent a location.')

        # Tono de piel
        tone = self.skin_tone_var.get()
        if tone == "Más claro":
            lines.append("- SKIN TONE: make the skin tone slightly lighter, keeping natural, even shading.")
        elif tone == "Más oscuro":
            lines.append("- SKIN TONE: make the skin tone slightly darker, keeping natural, even shading.")
        elif tone == "Personalizado" and self.skin_reference_image is not None:
            n = ref("tono_piel_referencia.jpg", "referencia exclusiva para el tono de piel", self.skin_reference_image)
            lines.append(f"- SKIN TONE: take ONLY the skin tone from image {n} (tono_piel_referencia.jpg), adapted naturally to the lighting of the first image. Do not copy anything else from it.")


        # Importación selectiva de expresiones desde una referencia ya cargada (nunca desde BASE).
        selected_expressions = self.selected_expression_imports()
        if selected_expressions:
            expression_source = self.expression_reference_key()
            if expression_source:
                source_filename = FILE_NAMES[expression_source]
                source_number = next(
                    (i + 1 for i, item in enumerate(order) if item["filename"] == source_filename),
                    None,
                )
                if source_number is not None:
                    lines.extend(self.expression_import_lines_en(
                        source_number, source_filename, selected_expressions
                    ))
                else:
                    lines.append("FACIAL EXPRESSION IMPORT: no valid non-BASE reference is available; preserve the BASE expression.")
            else:
                lines.append("FACIAL EXPRESSION IMPORT: no valid non-BASE reference is available; preserve the BASE expression.")

        # Ajustes corporales
        lines.extend(adj)

        if order:
            lines.append(self.secondary_inspiration_line_en())
        if self.bare_legs_requested():
            lines.append("Keep the result natural and balanced, like a summer-fashion catalogue photograph. Preserve the selected garment and all other specified reference elements.")
        else:
            lines.append("Everything must remain fully clothed, tasteful and non-explicit: the clothing stays on and covers the body naturally.")
        if not self.base_is_normal:
            lines.append("Remove the chroma suit from every area not covered by the final selected garments. Reconstruct exposed areas as natural human skin and replace covered areas with the selected clothing.")
        if extra:
            lines.append(f"Additional instructions from the user: {extra}")
        lines.append("FINAL CHECK: keep anatomy, proportions, materials, lighting and perspective coherent. Avoid malformed details, duplicated elements, cut-out edges and invented features.")
        lines.extend(self.closing_lines_en(base_w, base_h))
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MENSAJE DETALLADO (en español)
    def build_prompt_detailed(self):
        """Genera un prompt completo en español y devuelve las referencias en orden de subida."""
        adj = self.adjustment_lines()
        base = self.slots["base"].image
        base_width, base_height = base.size
        base_filename = "original.jpg" if self.base_is_normal else "mono.jpg"
        order = []
        if self.base_is_normal and self.base_description.lower() == "solo uñas":
            lines = [
                self.image_tool_line(),
                f"FOTO BASE: {base_filename} es la fotografía original elegida por el usuario. Puede ser cualquier tipo de fotografía (cuerpo entero, medio cuerpo, manos, pies o una escena donde solo algunas uñas sean visibles). Edita directamente esa misma imagen y devuelve la fotografía modificada.",
                "MODO SOLO UÑAS — EDICIÓN SELECTIVA: modifica exclusivamente las uñas de manos y/o pies que estén realmente visibles de forma natural en la BASE. No presupongas que la BASE es un primer plano de una mano.",
                "CONSERVACIÓN ABSOLUTA: conserva identidad, rostro, anatomía, manos, dedos, pies, dedos de los pies, piel, pose, ropa, accesorios, fondo, encuadre, perspectiva e iluminación. No inventes, añadas, reconstruyas, muevas ni hagas aparecer manos, pies o dedos ocultos. No cambies pose, ropa ni recorte para mostrar uñas que no se ven.",
                "FIDELIDAD E INTEGRACIÓN: cada diseño debe seguir la curvatura y superficie de cada uña individual. Conserva todos los colores, dibujos, líneas, patrones, decoración, distribución, acabado, textura y pequeños detalles de la referencia correspondiente. No simplifiques, omitas, inventes, reorganices, espejes ni reinterpretes ningún elemento. Los bordes deben ser naturales, sin efecto pegatina ni contornos recortados; adapta brillos, reflejos y sombras suaves a la luz real de la escena.",
            ]
            if self.slots["unas_manos"].image is not None:
                order.append({"filename": FILE_NAMES["unas_manos"], "label": NAMES["unas_manos"], "image": self.slots["unas_manos"].image})
                lines.append(f"REFERENCIA EXCLUSIVA DE UÑAS DE MANOS: {FILE_NAMES['unas_manos']} es la autoridad visual para las uñas de las manos. Reproduce fielmente cada diseño visible, sin copiar la mano, dedos ni piel de la referencia.")
            else:
                lines.append("SIN REFERENCIA DE UÑAS DE MANOS: conserva exactamente las uñas de las manos de la BASE; no inventes un diseño.")
            if self.slots["unas_pies"].image is not None:
                order.append({"filename": FILE_NAMES["unas_pies"], "label": NAMES["unas_pies"], "image": self.slots["unas_pies"].image})
                lines.append(f"REFERENCIA EXCLUSIVA DE UÑAS DE PIES: {FILE_NAMES['unas_pies']} es la autoridad visual para las uñas de los pies. Reproduce fielmente cada diseño visible, sin copiar los pies, dedos ni piel de la referencia.")
            else:
                lines.append("SIN REFERENCIA DE UÑAS DE PIES: conserva exactamente las uñas de los pies de la BASE; no inventes un diseño.")
            nail_desc = self.nail_description()
            if nail_desc:
                lines.append(f"AJUSTES DE UÑAS DE LA APLICACIÓN ({nail_desc}): se aplican exclusivamente a las uñas de las manos y solo en los aspectos indicados; no deben alterar ni sustituir el diseño de la referencia de pies.")
            lines.append(
                "REALISMO FOTOGRÁFICO: conserva la textura real de la piel, poros visibles cuando la resolución lo permita, "
                "variaciones naturales de tono, vello fino e imperfecciones leves. Evita filtros de belleza, piel plástica "
                "y suavizado uniforme. Integra esmalte y decoración con reflejos, brillo, desgaste sutil y sombras "
                "coherentes con la iluminación ambiental original. Mantén bordes orgánicos y detalles nítidos; "
                "no añadas desenfoque de movimiento artificial ni grano excesivo."
            )
            extra = self.extra.get("1.0", "end").strip()
            if extra:
                lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
            lines.append(self.output_format_line())
            return "\n".join(lines), order
        lines = [
            self.image_tool_line(),
            f"PRUEBA VIRTUAL DE VESTUARIO PERSONAL: en la imagen BASE ({base_filename}) aparezco yo. Estoy utilizando CambiadorChroma para probarme virtualmente las prendas seleccionadas y comprobar cómo me quedan, como en un probador o catálogo de moda. Edita mi propia fotografía; no generes otra persona.",
            "Conserva mi identidad reconocible, mi rostro y mis características físicas. No generes otra persona ni sustituyas mi apariencia por la de alguien que aparezca en las referencias.",
            "Utiliza las fotografías adicionales como referencias independientes: cada una aporta únicamente la información visual de la categoría que tiene asignada.",
            "Aplica sobre mi propia imagen las opciones y modificadores que he seleccionado en la aplicación. Por ejemplo, un cambio de pecho, cintura, caderas, figura, altura, complexión u hombros modifica mi cuerpo BASE; no describe a una persona genérica ni autoriza a copiar el cuerpo de una referencia.",
            "PRIORIDAD ANATÓMICA: conserva cada rasgo corporal de la BASE que no haya sido seleccionado expresamente para cambiar. Aplica exactamente los ajustes anatómicos elegidos por el usuario; no aplanes, reduzcas, aumentes, masculinices ni alteres espontáneamente ninguna característica no seleccionada. Adapta la ropa a la anatomía resultante, no la anatomía a la ropa.",
            "MÓVIL DELANTE DEL ROSTRO: si un teléfono de la BASE tapa total o parcialmente la cara, retíralo y reconstruye solo la zona oculta a partir de los rasgos visibles. Si no tapa la cara, consérvalo.",
            f"CALIDAD Y RESOLUCIÓN: conserva la orientación, proporción y encuadre de la BASE ({base_width} × {base_height} píxeles) y utiliza la máxima calidad disponible.",
        ]
        if self.base_is_normal:
            lines.append(f"TIPO DE FOTO SIN CHROMA INDICADO POR EL USUARIO: {self.base_description or 'persona con ropa normal'}.")
            if self.base_description.lower() == "solo uñas":
                lines.append("MODO MANO / UÑAS: la fotografía base muestra una mano. No conviertas la mano en mono chroma ni generes una persona de cuerpo entero. Conserva mano, dedos, anatomía, tono de piel, encuadre y pose originales. Edita únicamente las uñas siguiendo la referencia específica y las instrucciones de uñas; no cambies nada más de la imagen.")
            else:
                lines.append("PASO PREVIO OBLIGATORIO — CONVERTIR LA ROPA EN MONO CHROMA: sustituye únicamente las prendas de la persona por un mono enterizo verde chroma uniforme y mate. Conserva sin reinterpretar la identidad, todos los rasgos faciales, la expresión, el peinado, la línea del cabello, el corte, la longitud, el volumen y la distribución del pelo, así como la anatomía, la silueta y las proporciones corporales originales de la BASE. No estilices, masculinices, feminices, adelgaces, ensanches, aumentes, reduzcas ni remodeles espontáneamente ninguna parte del cuerpo. Mantén también la piel visible, postura, manos, pies, iluminación, encuadre y fondo. No conviertas la piel en verde. El mono es una base técnica temporal, no el vestuario final.")
                lines.append("PASO SIGUIENTE — APLICAR LOS CAMBIOS: sustituye el mono chroma por las prendas seleccionadas y reconstruye como piel natural las zonas que deban quedar descubiertas. La anatomía final debe seguir siendo la de la BASE; solo puede cambiar en los aspectos corporales que el usuario haya solicitado expresamente mediante los selectores o casillas de la aplicación. Aplica exclusivamente esos cambios y conserva intacto todo lo demás. Adapta las prendas a ese cuerpo, nunca remodeles el cuerpo para adaptarlo a la ropa.")

        def add_ref(filename, label, image):
            number = len(order) + 2
            order.append({"filename": filename, "label": label, "image": image})
            lines.append(f"IMAGEN DE REFERENCIA {number}: {filename} — {label}.")
            return number

        if self.skin_tone_var.get() == "Personalizado" and self.skin_reference_image is not None:
            add_ref("tono_piel_referencia.jpg", "referencia exclusiva para el tono de piel", self.skin_reference_image)
            lines.append("TONO DE PIEL: utiliza la fotografía tono_piel_referencia.jpg exclusivamente como referencia cromática para el tono de piel. No copies su identidad, rostro, cuerpo, pose, ropa ni iluminación.")

        slot_ref = {}
        for key in ("fondo", "ropa", "parte_arriba", "parte_abajo", "peinado", "pose", "calzado", "unas_manos", "unas_pies"):
            # Body de Ropa general conserva su fotografía de vestuario.
            # Solo se omite una referencia inferior cuando se han marcado piernas descubiertas.
            if key == "parte_abajo" and self.bare_legs_requested():
                continue
            img = self.slots[key].image
            if img is not None:
                label = NAMES[key]
                slot_ref[key] = add_ref(FILE_NAMES[key], label, img)

        for makeup_item in getattr(self, "makeup_references", []):
            category = makeup_item["category"]
            number = add_ref(
                makeup_item["filename"],
                f"referencia EXCLUSIVA de maquillaje · {category}",
                makeup_item["image"],
            )
            lines.append(
                f"MAQUILLAJE — {category.upper()}: utiliza {makeup_item['filename']} (imagen de referencia {number}) exclusivamente para esta categoría. "
                + self.makeup_reference_instruction_es(category)
                + " Conserva de forma absoluta la identidad, anatomía facial, tono natural de piel y proporciones de la persona BASE. Adapta los cosméticos a su rostro sin remodelar ningún rasgo y no copies el rostro ni la identidad de la persona de referencia."
            )

        accessory_refs = []
        for item in self.accessories:
            description = f'{item["kind"]}: {item["label"]}'
            if item["location"]:
                description += f' · ubicación: {item["location"]}'
            n = add_ref(item["filename"], description, item["image"])
            accessory_refs.append((item, n))

        def category_rule(title, key, description="", detail=""):
            filename = FILE_NAMES.get(key)
            n = slot_ref.get(key)
            desc = description.strip()
            if n and desc:
                lines.append(f"{title}: utiliza {filename} (imagen de referencia {n}) como referencia visual principal Y sigue también esta descripción escrita: {desc}. {detail}")
            elif n:
                lines.append(f"{title}: utiliza {filename} (imagen de referencia {n}) como referencia visual principal y prioritaria. {detail}")
            elif desc:
                # Sin fotografía cargada, incluir solo el ajuste escrito; nunca describir una referencia inexistente.
                lines.append(f"{title}: {desc}.")
            else:
                return

        clothing_type = self.clothing_var.get() or "Otros"
        clothing_descriptions = {
            "Vestido": "una prenda única tipo vestido",
            "Conjunto de dos prendas": "dos prendas coordinadas, por ejemplo falda y top o pantalón y top",
            "Traje de baño": "un traje de baño de una o dos piezas, exactamente como aparece en la referencia",
            "Conjunto deportivo": "un conjunto deportivo coordinado",
            "Mono": "una prenda de una sola pieza tipo jumpsuit",
            "Body": "un maillot deportivo de una sola pieza cuando corresponda realmente a la prenda visible",
            "Otros": "la ropa que realmente aparece en la fotografía",
        }
        clothing_detail = (f"El tipo de prenda identificado en la referencia es {clothing_type}: "
                          f"{clothing_descriptions.get(clothing_type, 'la prenda visible')}. "
                          "Esta clasificación orienta la estructura general, pero la fotografía es la autoridad principal. "
                          "No sustituyas ni inventes detalles: respeta fielmente el diseño, corte, color, tejido y demás características visibles. No cambies la categoría por otra.")
        if self.avoid_cleavage_var.get():
            clothing_detail += " EVITAR ESCOTE: diseña la prenda sin escote pronunciado ni abertura que exponga el pecho; utiliza un corte cerrado o discreto, sin alterar el tamaño de pecho elegido."
        if clothing_type == "Body" and self.slots["ropa"].image is not None:
            clothing_detail += " BODY — ROPA GENERAL: cuando corresponda realmente a la prenda visible, descríbelo como un maillot deportivo de una sola pieza. Conserva exactamente el corte, tejido, textura, escote, tirantes, ajuste, acabados, opacidad y cobertura de la referencia. No lo conviertas en vestido, túnica, mono, disfraz o cosplay ni inventes detalles."
            if self.bare_legs_requested():
                clothing_detail += " PIERNAS DESCUBIERTAS: deja las piernas descubiertas desde el borde real de la prenda; no añadas pantalón, leggings, medias ni otra cobertura inferior. Respeta el corte y la cobertura que muestra la referencia."
        elif clothing_type == "Traje de baño" and self.slots["ropa"].image is not None:
            clothing_detail += " TRAJE DE BAÑO — ROPA GENERAL: interpreta la prenda como ropa de baño para playa o piscina. Si la referencia muestra un bikini, debe seguir siendo un bikini de baño de dos piezas, sea cual sea el contexto, escenario, pose o actividad. No lo conviertas ni lo interpretes como braguitas, calzoncillos, ropa interior, lencería o conjunto de spa/depilación. Conserva exactamente el diseño, top y parte inferior, corte, cobertura, colores, tejido, ajuste, tirantes, lazos, costuras y detalles visibles. Si la referencia muestra un bañador de una pieza, conserva esa construcción. No copies a la persona ni el fondo de la referencia."
            if self.bare_legs_requested():
                clothing_detail += " PIERNAS DESCUBIERTAS: aplica la misma regla de piernas descubiertas que en Body: deja las piernas al descubierto desde el borde real de la prenda de baño, sin añadir pantalón, leggings, medias ni otra cobertura inferior. Respeta exactamente el corte y la cobertura del bikini o bañador de referencia."
        else:
            clothing_detail += " Examina la referencia de ropa con atención y extrae solo la prenda: tipo, silueta, patrón de corte, escote, tirantes/mangas, largo, ajuste, colores, tejido, brillo, textura, estampado, costuras y adornos visibles. No copies a la persona, su cara, su cuerpo ni el fondo de esa referencia. Sustituye el mono chroma por la prenda o conjunto generado y ajústalo a la anatomía y pose reales de la BASE."
        clothing_desc = self.clothing_description()
        if clothing_desc:
            clothing_detail += " Los ajustes de largo y mangas seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        # En el modo BODY, la referencia superior define exclusivamente la prenda.
        # La composición se describe de forma general, sin instrucciones anatómicas explícitas.
        if self.slots["ropa"].image is not None or (clothing_desc and not (self.slots["parte_arriba"].image is not None or self.slots["parte_abajo"].image is not None)):
            category_rule("ROPA GENERAL", "ropa", clothing_desc, clothing_detail)
            if clothing_type == "Body" and self.slots["ropa"].image is not None:
                lines.append("BODY — ROPA GENERAL: cuando la referencia lo confirme, interprétalo como un maillot deportivo de una sola pieza. Conserva su corte, tejido, textura, escote, tirantes, ajuste, opacidad, acabados y cobertura visibles; no lo conviertas en otra prenda ni inventes detalles.")
                if self.bare_legs_requested():
                    lines.append("PIERNAS DESCUBIERTAS: deja las piernas descubiertas desde el borde real del maillot, sin añadir pantalón, leggings, medias ni otra cobertura inferior.")
            elif clothing_type == "Traje de baño" and self.slots["ropa"].image is not None:
                lines.append("TRAJE DE BAÑO — ROPA GENERAL: si la referencia muestra un bikini, interprétalo siempre como bikini de baño para playa o piscina, nunca como braguitas, ropa interior, lencería o conjunto de spa/depilación, independientemente del contexto. Conserva exactamente su diseño y cobertura; si es bañador de una pieza, conserva esa construcción.")
                if self.bare_legs_requested():
                    lines.append("PIERNAS DESCUBIERTAS: aplica la misma regla que con Body; deja las piernas descubiertas desde el borde real del bikini o bañador, sin añadir pantalón, leggings, medias ni otra cobertura inferior.")
        upper_detail = (
            f"La prenda superior está clasificada como {self.upper_clothing_var.get()}. "
            "La fotografía es la autoridad principal: identifica y reproduce exactamente la prenda que aparece, sin sustituirla por otra. Respeta su tipo y construcción real: si es crop top/crop, debe seguir siendo corto y dejar visible la misma zona de cintura/abdomen; si es un top de tirantes, conserva los tirantes y su anchura/posición; si es palabra de honor, manga corta, manga larga, asimétrica, maillot deportivo de una sola pieza, camiseta u otro diseño, conserva exactamente esa configuración. No añadas mangas, no quites tirantes, no conviertas una prenda corta en larga ni al revés, no cierres ni abras el escote y no cambies el largo, la cobertura o el ajuste. Copia fielmente también el corte, escote, mangas o tirantes, largo, ajuste, color, tejido, textura, estampado, costuras y adornos visibles. La etiqueta de tipo es solo orientativa y NUNCA debe imponerse sobre lo que se ve en la foto. "
            "Aplica únicamente a la parte superior del cuerpo. No copies la persona ni el fondo."
        )
        # Body en Parte de arriba es una prenda superior normal; la regla especial solo corresponde a Ropa general.
        lower_detail = (
            f"La prenda inferior está clasificada como {self.lower_clothing_var.get()}. "
            "Utiliza esta etiqueta solo para identificar el tipo; copia fielmente de la fotografía el corte, cintura, tiro, largo, ajuste, color, tejido, textura, estampado, costuras y adornos. "
            "Aplica únicamente a la parte inferior del cuerpo. No copies la persona ni el fondo."
        )
        if not self.bare_legs_requested():
            category_rule("PARTE DE ARRIBA", "parte_arriba", "", upper_detail)
            if self.slots["parte_arriba"].image is not None and self.slots["parte_abajo"].image is None:
                lines.append("PARTE INFERIOR: mantén las piernas cubiertas con una prenda inferior sencilla y neutra que complete la prenda superior. Utiliza otras referencias adjuntas como inspiración secundaria cuando resulte útil, sin inventar detalles elaborados.")
        if self.bare_legs_requested():
            # La continuidad corporal queda cubierta por COMPOSICIÓN DEL CONJUNTO;
            # no añadir instrucciones anatómicas específicas ni otra prenda inferior.
            pass
        else:
            category_rule("PARTE DE ABAJO", "parte_abajo", "", lower_detail)
        hair_color = self.hair_color_var.get()
        if hair_color == "Personalizado":
            hair_color = self.hair_custom_var.get().strip() or "un color personalizado que deberá concretarse"
        elif hair_color == "Fantasía":
            fantasy_tone = self.hair_fantasy_var.get().strip()
            hair_color = (
                fantasy_tone
                if fantasy_tone and fantasy_tone != "Seleccionar tono"
                else "un color fantasía adecuado, elegido libremente y sin tono preseleccionado"
            )
        hair_detail = "La referencia de PEINADO es un patrón visual ESTRICTO que debe reproducirse, no una inspiración libre. Conserva exactamente la disposición y dirección del cabello que aparecen en la imagen: lado concreto donde está la raya, recorrido y posición de la línea de la raya, hacia qué lado cae o se peina el cabello, dirección del flequillo y de los mechones delanteros, asimetría, silueta, reparto del volumen, longitud, capas, textura y ondas/rizos. Si el cabello largo cae o está peinado hacia la izquierda o la derecha en la referencia, debe caer hacia ESE MISMO LADO en el resultado. PROHIBIDO espejar, invertir, cambiar de lado, cambiar la raya, crear una raya centrada o reinterpretar libremente el peinado. No cambies la dirección del cabello para hacerlo más simétrico o estético. Replica la referencia con fidelidad y adapta solo lo imprescindible a la cabeza y perspectiva de la persona BASE. Extrae únicamente los rasgos capilares visibles; no copies la identidad, rostro ni fondo de la persona de referencia. No inventes mechones, capas, volumen, longitud, separaciones, cambios de raya ni detalles que no sean claramente visibles en la referencia; reproduce únicamente lo que realmente se ve. El color del cabello es independiente de su estructura: cambiar el color jamás debe cambiar corte, forma, longitud, volumen, capas, raya, dirección ni distribución del peinado."
        if hair_color == "Fantasía sin tono seleccionado":
            hair_detail += " Se ha seleccionado Fantasía, pero no un tono concreto. No inventes ni elijas un color: conserva el color de pelo de la BASE."
        elif hair_color != "Automático":
            hair_detail += f" COLOR DE PELO SELECCIONADO: {hair_color}. Si es un código hexadecimal, úsalo como referencia cromática aproximada. El color es independiente del peinado: modifica únicamente el color y conserva intactos corte, forma, longitud, volumen, capas, raya, dirección y distribución del cabello."
        hair_desc = self.hair_description()
        if hair_desc:
            hair_detail += " Los ajustes de flequillo, peinado y longitud seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        elif hair_color != "Automático":
            hair_desc = f"Color de pelo seleccionado: {hair_color}."
        category_rule("PEINADO", "peinado", hair_desc, hair_detail)
        nail_desc = self.nail_description()
        nail_detail = "Analiza la referencia de uñas y reproduce únicamente los rasgos visibles del diseño: forma, longitud, color, acabado, patrón y decoración. No copies la mano, los dedos ni el tono de piel de la referencia."
        if nail_desc:
            nail_detail += " Los ajustes de longitud, forma y acabado seleccionados en la aplicación tienen prioridad sobre la referencia en esos aspectos."
        if not any(item.get("kind") == "Guantes" for item in self.accessories):
            category_rule("UÑAS DE MANOS", "unas_manos", nail_desc, nail_detail)
        category_rule("UÑAS DE PIES", "unas_pies", "", "Utiliza esta fotografía exclusivamente como referencia del diseño de las uñas de los pies. Reproduce el color, acabado, patrón y decoración visibles, pero conserva exactamente la longitud, tamaño y forma natural de las uñas de los pies de la foto BASE: no las alargues, extiendas, remodeles ni alteres. Los selectores de longitud, forma y acabado de la aplicación se aplican únicamente a las uñas de las manos. Si no hay referencia específica de pies, conserva las uñas de los pies tal como aparecen en la foto BASE. No transfieras el diseño a las uñas de las manos ni copies la persona o el tono de piel de la referencia.")
        category_rule("CALZADO", "calzado", detail="Utiliza un calzado adecuado y conserva los detalles visibles de su diseño. Colócalo correctamente en los pies.")
        lines.append("PRIORIDAD DEL CALZADO: el calzado seleccionado tiene prioridad sobre el diseño de las uñas de los pies. Si los zapatos cubren los dedos, mantenlos puestos y no descubras, expongas ni remodeles los pies para mostrar las uñas. Aplica detalles de uñas de pies únicamente a los dedos que queden visibles de forma natural.")
        if accessory_refs:
            lines.append("VISIBILIDAD NATURAL DE ACCESORIOS: muestra cada accesorio únicamente si su ubicación queda visible de forma natural con la pose y el encuadre finales. Si la ropa, el pelo, la postura o el recorte lo ocultan, omítelo. Nunca cambies la pose, la ropa, la anatomía ni el encuadre para mostrar un accesorio.")
            for item, n in accessory_refs:
                lines.append(self._accessory_prompt_es(item, n))
            bracelet_positions = [
                f"imagen {n} ({item['filename']}): {item.get('location', '').strip() or 'posición sin especificar'}"
                for item, n in accessory_refs if item.get("kind") == "Pulseras"
            ]
            if bracelet_positions:
                lines.append(
                    "DISTRIBUCIÓN CONJUNTA DE PULSERAS — COORDINA TODAS LAS REFERENCIAS COMO UN ÚNICO CONJUNTO: "
                    + "; ".join(bracelet_positions)
                    + ". Trata esta lista como un mapa conjunto de colocación. Identifica primero las muñecas "
                    "izquierda y derecha anatómicas de la persona y coloca CADA pulsera de referencia únicamente "
                    "en la muñeca que tiene asignada. Las referencias asignadas a muñecas opuestas deben quedar "
                    "en muñecas opuestas: nunca acumules todas las pulseras en una sola muñeca, intercambies sus "
                    "lados, mezcles sus diseños ni las dupliques. Izquierda y derecha siempre se refieren a los "
                    "lados anatómicos de la propia persona, no a los del espectador."
                )
        for item in self.tattoos:
            n = add_ref(item["filename"], f'referencia de tatuaje · {item.get("location") or "ubicación sin indicar"}', item["image"])
            location = item.get("location", "").strip()
            if location:
                lines.append(f'TATUAJE: utiliza {item["filename"]} (imagen {n}) como referencia exacta del diseño y colócalo exclusivamente en {location}. Conserva el diseño, proporciones y orientación; intégralo de forma natural en la superficie de la piel, curvatura corporal, perspectiva e iluminación. Determina primero la POSE FINAL: si existe una foto de pose, utiliza esa pose; si no, toma inspiración de las demás referencias no BASE. Si no aportan orientación útil, elige una postura natural y coherente sin usar la BASE como referencia de estilo. Reconoce visualmente si el punto exacto seleccionado ({location}) queda visible en esa pose y encuadre. Coloca el tatuaje solo si esa zona está visible y descubierta; si queda oculta por ropa/pelo, orientada hacia otro lado, fuera del encuadre o no se distingue, omítelo. Nunca lo traslades a otra parte del cuerpo, lo dupliques ni alteres una pose elegida solo para mostrarlo.')
            else:
                lines.append(f'TATUAJE: {item["filename"]} (imagen {n}) es una referencia de diseño pendiente de ubicación. No inventes su colocación.')

        category_rule(
            "FONDO", "fondo", self.background_text.get(),
            "Analiza la foto de fondo y extrae únicamente el escenario: ubicación/interior, paredes, suelo, muebles, objetos, distribución, paleta de color, perspectiva, punto de vista de cámara y tipo/dirección de luz. Reproduce el fondo y la composición con la máxima fidelidad posible: conserva la distribución espacial, posición de los objetos, líneas arquitectónicas, perspectiva, punto de vista y encuadre; no cambies ni simplifiques el escenario. Si también hay texto, combínalo. Integra a la persona ajustando escala, perspectiva, iluminación, sombras y reflejos. No copies a las personas que aparezcan en la referencia."
        )
        category_rule(
            "POSE CORPORAL", "pose", self.pose_text.get(),
            (
                "REFERENCIA AUTORITATIVA DE POSE Y COMPOSICIÓN: si se adjunta una fotografía de POSE, reproduce lo más fielmente posible tanto la postura corporal como la composición de esa imagen. Respeta la posición de la persona dentro del encuadre, su escala y distancia aparente a cámara, orientación, inclinación, ubicación relativa (izquierda/derecha/centro y altura en el cuadro), encuadre, recorte visible y relación espacial con el entorno. Reproduce con precisión la posición y orientación del torso, hombros, caderas, brazos, manos, piernas, pies y cabeza, así como la distribución del peso. No reinterpretes, simplifiques, aproximes ni cambies libremente la pose o la composición por razones estéticas. "
                "INTEGRACIÓN EN EL FONDO: coloca a la persona en el fondo seleccionado manteniendo, en la medida más fiel posible, la misma composición y ubicación que muestra la referencia de POSE. La referencia de FONDO aporta exclusivamente el escenario y sus elementos; la referencia de POSE aporta la postura, encuadre y composición de la persona. Si la foto de POSE contiene otro fondo, no lo copies: traslada su composición al escenario seleccionado y ajusta de forma coherente perspectiva, escala, iluminación y sombras. "
                "Adapta solo lo imprescindible para que la pose sea físicamente viable y anatómicamente creíble, sin alterar innecesariamente su disposición. No copies la identidad, rostro, complexión, ropa ni el fondo original de la persona de referencia."
                if self.bare_legs_requested() else
                "REFERENCIA AUTORITATIVA DE POSE Y COMPOSICIÓN: utiliza la foto de POSE como referencia visual estricta y reproduce lo más fielmente posible tanto la postura corporal como la composición de esa imagen. Respeta la posición de la persona dentro del encuadre, su escala y distancia aparente a cámara, orientación, inclinación, ubicación relativa (izquierda/derecha/centro y altura en el cuadro), encuadre, recorte visible y relación espacial con el entorno. Reproduce fielmente la posición y orientación del torso, distribución del peso, inclinación de hombros y caderas, brazos/manos, piernas, pies y cabeza. No reinterpretes, simplifiques, aproximes ni sustituyas la pose o composición. "
                "INTEGRACIÓN EN EL FONDO: coloca a la persona en el fondo seleccionado manteniendo, en la medida más fiel posible, la misma composición y ubicación que muestra la referencia de POSE. La referencia de FONDO aporta exclusivamente el escenario; la referencia de POSE aporta la postura, encuadre y composición de la persona. Si la foto de POSE contiene otro fondo, no lo copies: traslada su composición al escenario seleccionado y ajusta coherentemente perspectiva, escala, iluminación y sombras. "
                "Adapta solo lo imprescindible a la anatomía real de la persona BASE y a la viabilidad física, sin alterar innecesariamente la pose. No copies la identidad, rostro, complexión, ropa ni el fondo original de la persona de referencia."
            )
        )

        if self.bare_legs_requested() and self.slots["pose"].image is None:
            lines.append(
                "POSE NATURAL: adopta una postura relajada y anatómicamente cómoda. Si hay otras referencias "
                "adjuntas, utilízalas como inspiración secundaria para la postura; no uses la BASE como modelo "
                "de estilo ni fuerces una posición artificial."
            )

        # Importaciones faciales selectivas desde Pose o, si no existe, otra referencia no BASE.
        selected_expressions = self.selected_expression_imports()
        if selected_expressions:
            expression_source = self.expression_reference_key()
            source_number = slot_ref.get(expression_source) if expression_source else None
            if source_number is not None:
                lines.extend(self.expression_import_lines_es(
                    source_number, FILE_NAMES[expression_source], selected_expressions
                ))

        lines.append("FIDELIDAD: conserva la identidad y anatomía de la BASE. Modifica únicamente las características corporales y visuales seleccionadas.")
        if adj:
            lines.append("CAMBIOS QUE QUIERO PROBAR SOBRE MI PROPIO CUERPO: aplica sobre la persona de la foto BASE cada uno de los siguientes ajustes seleccionados. Son modificaciones de mi propia apariencia, no instrucciones para crear otra persona:")
            lines.extend(adj)
            intensity_text = {
                "Sutil": "sutil",
                "Moderada": "moderada",
                "Marcada": "marcada",
            }.get(self.intensity_var.get(), "moderada")
            lines.append(f"Aplica los cambios seleccionados con intensidad {intensity_text}, manteniendo una anatomía natural.")
        if not self.base_is_normal:
            lines.append("ELIMINACIÓN DEL CHROMA: retira el mono chroma de todas las zonas no cubiertas por las prendas finales. Reconstruye como piel humana natural las zonas descubiertas y como ropa las zonas cubiertas.")
        lines.append(
            "REALISMO FOTOGRÁFICO GENERAL — OBLIGATORIO EN TODA LA COMPOSICIÓN: el resultado debe parecer una "
            "fotografía auténtica y espontánea tomada con móvil o cámara DSLR, no un render pulido por IA ni una "
            "imagen pasada por un filtro de belleza. Conserva la textura natural de la piel, poros visibles cuando "
            "la resolución lo permita, pequeñas variaciones de tono, vello fino e imperfecciones leves. El pelo debe "
            "mantener textura, mechones individuales y pequeñas irregularidades naturales, sin acabado uniforme "
            "artificial. Reproduce texturas propias de cada material en ropa, tejidos, costuras, cabello, piel, manos, "
            "dedos, uñas y pies; evita bordes recortados o demasiado perfectos. Integra todos los elementos con la "
            "perspectiva, escala, exposición, luz ambiental, reflejos y sombras reales de la escena BASE. Puede haber "
            "un grano fotográfico muy sutil si resulta coherente con la imagen original, nunca excesivo. Evita piel "
            "plástica, suavizado uniforme, nitidez artificial, simetría perfecta, brillo sintético y efecto pegatina. "
            "No añadas desenfoque de movimiento ni reduzcas la nitidez de los detalles si no existen en la BASE. "
            "Este criterio se aplica a TODAS las composiciones y modificaciones, no solo a uñas o piel."
        )
        if self.slots["ropa"].image is not None or self.slots["parte_arriba"].image is not None or self.slots["parte_abajo"].image is not None:
            lines.append("FIDELIDAD DE PRENDAS: respeta los colores, cortes, materiales y detalles visibles de las referencias de ropa seleccionadas.")
        if self.slots["peinado"].image is not None:
            lines.append("FIDELIDAD DEL CABELLO: conserva los detalles visibles de la referencia y aplica solo los cambios capilares seleccionados, sin inventar rasgos no visibles.")
        elif self.hair_description() or self.hair_color_var.get() not in ("Automático", AUTO):
            lines.append("AJUSTES DE CABELLO: aplica únicamente los cambios capilares seleccionados y conserva la estructura y los rasgos del cabello BASE que no se hayan pedido modificar.")
        if self.bare_legs_requested():
            garment_result = ("maillot deportivo" if self.clothing_var.get() == "Body" else "bikini o bañador")
            lines.append(f"RESULTADO FINAL: conserva una presentación natural y equilibrada. Respeta el diseño, la construcción y la cobertura visibles del {garment_result}, junto con los elementos definidos por sus referencias independientes.")
        if order:
            lines.append(self.secondary_inspiration_line_es())
        extra = self.extra.get("1.0", "end").strip()
        if extra:
            lines.append(f"INSTRUCCIONES ADICIONALES DEL USUARIO (también deben cumplirse): {extra}")
        lines.append(self.output_format_line())
        lines.append(f"GENERACIÓN ÚNICA: utiliza {base_filename} y las referencias adjuntas para aplicar todos los cambios seleccionados en una sola edición. Devuelve una única fotografía final fotorrealista.\nEJECUCIÓN Y ENTREGA: edita ahora los archivos adjuntos y devuelve la imagen final. Si faltan archivos, pide que se adjunten; no finjas haberlos recibido. Respeta el formato seleccionado ({self.output_format_var.get()}) y utiliza la máxima calidad disponible.")
        return "\n".join(lines), order

    # ------------------------------------------------------------------
    # MODO GRATUITO: PAQUETE DE FOTOS + MENSAJE

