import os
import subprocess
import sys
import time

import uno
from com.sun.star.beans import PropertyValue


def prop(nombre, valor):
    p = PropertyValue()
    p.Name = nombre
    p.Value = valor
    return p


def conectar(perfil):
    proceso = subprocess.Popen([
        os.path.join(os.path.dirname(sys.executable), "soffice"),
        "--headless", "--norestore", "--invisible",
        "-env:UserInstallation=file://" + perfil,
        "--accept=socket,host=127.0.0.1,port=2099;urp;",
    ])
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    for _ in range(60):
        try:
            ctx = resolver.resolve("uno:socket,host=127.0.0.1,port=2099;urp;StarOffice.ComponentContext")
            return proceso, ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        except Exception:
            time.sleep(1)
    raise RuntimeError("no arrancó LibreOffice")


def main():
    perfil, salida, *archivos = sys.argv[1:]
    proceso, escritorio = conectar(perfil)
    try:
        for archivo in archivos:
            doc = escritorio.loadComponentFromURL(uno.systemPathToFileUrl(archivo), "_blank", 0, (prop("Hidden", True),))
            textos = doc.getText().createEnumeration()
            while textos.hasMoreElements():
                parrafo = textos.nextElement()
                if parrafo.supportsService("com.sun.star.text.Paragraph") and parrafo.getString().strip() in ("Contenido", "Contents"):
                    parrafo.OutlineLevel = 0
            indices = doc.getDocumentIndexes()
            for i in range(indices.getCount()):
                indices.getByIndex(i).update()
            doc.getTextFields().refresh()
            nombre = os.path.splitext(os.path.basename(archivo))[0] + ".pdf"
            doc.storeToURL(uno.systemPathToFileUrl(os.path.join(salida, nombre)), (prop("FilterName", "writer_pdf_Export"),))
            doc.close(True)
            print("ok", nombre)
    finally:
        try:
            escritorio.terminate()
        except Exception:
            pass
        proceso.wait(timeout=60)


main()
