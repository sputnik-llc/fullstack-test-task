"use client";

import {Button, Form, Modal} from "react-bootstrap";
import {SubmitEventHandler} from "react";

interface CustomModalInterface {
    show: boolean
    onHide: CallableFunction
    handleSubmit: SubmitEventHandler<HTMLFormElement>
    title: string
    setTitle: CallableFunction
    setSelectedFile: CallableFunction
    setShowModal: CallableFunction
    isSubmitting: boolean
}

export default function CustomModal(
    {
        show,
        onHide,
        handleSubmit,
        title,
        setTitle,
        setSelectedFile,
        setShowModal,
        isSubmitting
    }: CustomModalInterface
) {
    return <Modal show={show} onHide={() => onHide(false)} centered>
        <Form onSubmit={handleSubmit}>
            <Modal.Header closeButton>
                <Modal.Title>Добавить файл</Modal.Title>
            </Modal.Header>
            <Modal.Body>
                <Form.Group className="mb-3">
                    <Form.Label>Название</Form.Label>
                    <Form.Control
                        value={title}
                        onChange={(event) => setTitle(event.target.value)}
                        placeholder="Например, Договор с подрядчиком"
                    />
                </Form.Group>
                <Form.Group>
                    <Form.Label>Файл</Form.Label>
                    <Form.Control
                        type="file"
                        onChange={(event) =>
                            setSelectedFile((event.target as HTMLInputElement).files?.[0] ?? null)
                        }
                    />
                </Form.Group>
            </Modal.Body>
            <Modal.Footer>
                <Button variant="outline-secondary" onClick={() => setShowModal(false)}>
                    Отмена
                </Button>
                <Button type="submit" variant="primary" disabled={isSubmitting}>
                    {isSubmitting ? "Загрузка..." : "Сохранить"}
                </Button>
            </Modal.Footer>
        </Form>
    </Modal>
}